"""TNET3-08 (cap. 2 §2.5.1, §2.6.2 e §2.6.4; DEC-041, item 6): repositórios PostgreSQL do replay.

Camada "persistência (implementações)" (cap. 2 §2.3.1): `sqlalchemy` Core e `psycopg`, sobre as `sa.Table`
de `tabelas.py` (espelho da revisão `0001_replay_temporal`). O schema vem do `search_path` do engine.

`PreparacoesPostgres` — `PreparationRepository` (`src/persistence/ports.py`):
- `importar(preparacao)`: **uma** transação (`conexao.begin()`): INSERT em `hydraulic_preparations` e
  `COPY … FROM STDIN` (psycopg 3, na mesma conexão) em `hydraulic_samples`, `hydraulic_node_results` e
  `hydraulic_link_results`; antes do COMMIT, as contagens gravadas são conferidas com as da preparação.
  Qualquer erro desfaz tudo (rollback total).
  - reimportação (PK `id` ou UNIQUE `manifest_sha256` de `hydraulic_preparations`, SQLSTATE 23505) ->
    `PreparacaoJaRegistrada`, sem nenhum efeito: o INSERT do cabeçalho é a primeira escrita, e duas
    importações concorrentes do mesmo ID se serializam na chave (a segunda espera a primeira e é recusada);
  - outra restrição do banco (CHECK, chave das linhas, FK; classe 23) ou valor recusado pelo tipo da
    coluna (faixa de `smallint`/`integer`, JSON inválido para `jsonb`; classe 22, REV-M1) ->
    `PreparacaoInvalida`. Só os comandos da importação passam por essa conversão: a abertura da conexão
    (com o `SET ROLE` do engine, cujo papel inexistente dá 22023, também classe 22) fica fora dela. Os
    demais erros do banco (permissão, conexão, `SET ROLE`, schema) sobem como estão: não são defeitos da
    preparação, e o chamador os trata (o `tools/importar_preparacao.py` sai com 2).
  O processo usa o papel `aquagraph_prep` (SELECT e INSERT nas `hydraulic_*`; cap. 2 §2.6.4), que o
  `tools/importar_preparacao.py` define; as tabelas são append-only por gatilho (cap. 2 §2.6.5).
- `obter(id)`: a preparação com as linhas, ordenadas por (índice, ID nativo `COLLATE "C"`), igual à
  importada (`diretorio=None`); None se ausente.

`ReplayRepository` e `ReplayReadRepository` entram aqui na TNET3-09/TNET3-10.
"""

from collections.abc import Iterable, Sequence

import psycopg
from psycopg import sql
import sqlalchemy as sa
from sqlalchemy.engine import Connection, Engine

from src.persistence.postgres import tabelas
from src.replay.preparacao import (
    AmostraPreparada, LinhaLigacaoPreparada, LinhaNoPreparada, PreparacaoInvalida, PreparacaoJaRegistrada,
    PreparacaoValidada,
)


VIOLACAO_UNICIDADE = "23505"

_COLUNAS_AMOSTRAS = ("preparation_id", "sample_index", "elapsed_s", "simulated_at")
_COLUNAS_NOS = ("preparation_id", "sample_index", "node_id", "node_type", "pressao_mca", "carga_hidraulica_m",
                "demanda_ls", "qualidade_trace_pct")
_COLUNAS_LIGACOES = ("preparation_id", "sample_index", "link_id", "link_type", "no_montante_id", "no_jusante_id",
                     "vazao_ls", "velocidade_ms", "perda_carga_m", "estado_codigo")


def _erro_do_driver(erro: BaseException) -> psycopg.Error | None:
    if isinstance(erro, psycopg.Error):
        return erro
    original = getattr(erro, "orig", None)
    return original if isinstance(original, psycopg.Error) else None


class PreparacoesPostgres:
    """`PreparationRepository` sobre o PostgreSQL (append-only; uma transação por importação)."""

    def __init__(self, engine: Engine) -> None:
        if not isinstance(engine, Engine):
            raise TypeError("engine deve ser um sqlalchemy.engine.Engine (src/persistence/postgres/engine.py)")
        self._engine = engine

    # -- escrita -------------------------------------------------------------------------------

    def importar(self, preparacao: PreparacaoValidada) -> str:
        if not isinstance(preparacao, PreparacaoValidada):
            raise TypeError("importar recebe uma PreparacaoValidada (src/replay/preparacao.py)")
        # A conexão (e o `SET ROLE` do evento `connect` do engine) fica FORA da conversão: papel inexistente
        # (22023, também classe 22), senha, rede ou pool esgotado sobem como estão, não como preparação recusada.
        with self._engine.connect() as conexao:
            try:
                with conexao.begin():
                    conexao.execute(sa.insert(tabelas.hydraulic_preparations).values(
                        id=preparacao.id, scenario_id=preparacao.scenario_id,
                        network_sha256=preparacao.network_sha256, manifest_sha256=preparacao.manifest_sha256,
                        simulated_start=preparacao.simulated_start, sample_step_s=preparacao.sample_step_s,
                        sample_count=preparacao.sample_count, source=preparacao.source,
                        contract_version=preparacao.contract_version, manifest=preparacao.manifest))
                    pid = preparacao.id
                    self._copiar(conexao, tabelas.hydraulic_samples.name, _COLUNAS_AMOSTRAS,
                                 ((pid, *amostra) for amostra in preparacao.amostras))
                    self._copiar(conexao, tabelas.hydraulic_node_results.name, _COLUNAS_NOS,
                                 ((pid, *no) for no in preparacao.nos))
                    self._copiar(conexao, tabelas.hydraulic_link_results.name, _COLUNAS_LIGACOES,
                                 ((pid, *ligacao) for ligacao in preparacao.ligacoes))
                    self._conferir_gravado(conexao, preparacao)
            except (sa.exc.DBAPIError, psycopg.Error) as erro:
                # Só erros dos comandos da própria importação (INSERT, COPY, conferência) chegam aqui.
                driver = _erro_do_driver(erro)
                if driver is None or not isinstance(driver, (psycopg.errors.IntegrityError,
                                                             psycopg.errors.DataError)):
                    raise               # permissão, conexão, schema: não é um defeito da preparação
                if (driver.sqlstate == VIOLACAO_UNICIDADE
                        and driver.diag.table_name == tabelas.hydraulic_preparations.name):
                    raise PreparacaoJaRegistrada(
                        f"preparação já registrada (append-only): {preparacao.id}") from None
                # 23xxx (CHECK, chave, FK) ou 22xxx (valor fora da faixa do tipo, JSON inválido para jsonb): REV-M1
                raise PreparacaoInvalida(
                    f"restrição do banco violada ({driver.sqlstate}, {driver.diag.table_name or 'sem tabela'}): "
                    f"{driver.diag.message_primary}") from erro
        return preparacao.id

    def _copiar(self, conexao: Connection, tabela: str, colunas: Sequence[str], linhas: Iterable[tuple]) -> None:
        """`COPY tabela (colunas) FROM STDIN` na conexão (e na transação) do SQLAlchemy."""
        comando = sql.SQL("COPY {} ({}) FROM STDIN").format(
            sql.Identifier(tabela), sql.SQL(", ").join(map(sql.Identifier, colunas)))
        with conexao.connection.driver_connection.cursor() as cursor:
            with cursor.copy(comando) as copia:
                for linha in linhas:
                    copia.write_row(linha)

    def _conferir_gravado(self, conexao: Connection, preparacao: PreparacaoValidada) -> None:
        """Contagens gravadas = contagens da preparação, antes do COMMIT (importação parcial é recusada)."""
        esperadas = {tabelas.hydraulic_samples: len(preparacao.amostras),
                     tabelas.hydraulic_node_results: len(preparacao.nos),
                     tabelas.hydraulic_link_results: len(preparacao.ligacoes)}
        for tabela, esperada in esperadas.items():
            gravada = conexao.execute(sa.select(sa.func.count()).select_from(tabela).where(
                tabela.c.preparation_id == preparacao.id)).scalar_one()
            if gravada != esperada:
                raise PreparacaoInvalida(f"importação parcial em {tabela.name}: {gravada} linhas, esperado {esperada}")

    # -- leitura -------------------------------------------------------------------------------

    def obter(self, preparation_id: str) -> PreparacaoValidada | None:
        p, s = tabelas.hydraulic_preparations, tabelas.hydraulic_samples
        n, l = tabelas.hydraulic_node_results, tabelas.hydraulic_link_results
        with self._engine.connect() as conexao:
            cabecalho = conexao.execute(sa.select(p).where(p.c.id == preparation_id)).mappings().one_or_none()
            if cabecalho is None:
                return None
            amostras = conexao.execute(
                sa.select(s.c.sample_index, s.c.elapsed_s, s.c.simulated_at)
                .where(s.c.preparation_id == preparation_id).order_by(s.c.sample_index)).all()
            nos = conexao.execute(
                sa.select(n.c.sample_index, n.c.node_id, n.c.node_type, n.c.pressao_mca, n.c.carga_hidraulica_m,
                          n.c.demanda_ls, n.c.qualidade_trace_pct)
                .where(n.c.preparation_id == preparation_id)
                .order_by(n.c.sample_index, n.c.node_id.collate("C"))).all()
            ligacoes = conexao.execute(
                sa.select(l.c.sample_index, l.c.link_id, l.c.link_type, l.c.no_montante_id, l.c.no_jusante_id,
                          l.c.vazao_ls, l.c.velocidade_ms, l.c.perda_carga_m, l.c.estado_codigo)
                .where(l.c.preparation_id == preparation_id)
                .order_by(l.c.sample_index, l.c.link_id.collate("C"))).all()
        return PreparacaoValidada(
            id=cabecalho["id"], scenario_id=cabecalho["scenario_id"], network_sha256=cabecalho["network_sha256"],
            manifest_sha256=cabecalho["manifest_sha256"], simulated_start=cabecalho["simulated_start"],
            sample_step_s=cabecalho["sample_step_s"], sample_count=cabecalho["sample_count"],
            source=cabecalho["source"], contract_version=cabecalho["contract_version"],
            manifest=cabecalho["manifest"],
            amostras=tuple(AmostraPreparada(*linha) for linha in amostras),
            nos=tuple(LinhaNoPreparada(*linha) for linha in nos),
            ligacoes=tuple(LinhaLigacaoPreparada(*linha) for linha in ligacoes),
        )
