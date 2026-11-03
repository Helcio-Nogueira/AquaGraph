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

`ReplayPostgres` — `ReplayRepository` (TNET3-09; cap. 2 §2.5.1 e §2.5.3; contrato do replay v2, "Esquema" item 6;
DEC-041, itens 2–4; DEC-042, item 4), com o papel `aquagraph_worker` (cap. 2 §2.6.4):
- `aplicar(replay_id, transicao, …)`: **uma** transação: `SELECT … FOR UPDATE OF replay_runs` (com a preparação
  no JOIN, sem bloqueá-la); `agora=None` -> `SELECT clock_timestamp()` depois do bloqueio (relógio único, DEC-041,
  item 2); `ReplayClock.reidratar`; transição pura; conferência (`ports.conferir_transicao`, a mesma da memória); e,
  se houve efeito, INSERT das liberações (`available_at = agora`), UPDATE de `replay_runs` condicionado à
  `revision` lida (`revision + 1`; 0 linhas -> `ConflitoRevisao`) e, se o estado mudou, INSERT em
  `replay_transitions`. Transição sem efeito (`ports.tem_efeito`: nada liberado e o mesmo estado) não grava
  nada (tick repetido não duplica, e duas conexões concorrentes se serializam no bloqueio: a segunda vê o
  efeito da primeira e não acrescenta nada). Qualquer erro: rollback.
- `criar`: INSERT em `replay_runs` (`pendente`) e a transição de criação (`revision` 0, `de` NULL) na mesma
  transação; SQLSTATE 23505 na PK -> `ReproducaoJaRegistrada` (CA-052), no índice `replay_runs_um_ativo` ->
  `ReproducaoAtivaExistente` (DEC-042, item 4); 23503 (FK da preparação) -> `PreparacaoNaoRegistrada`.
- `obter`, `liberacoes`, `transicoes`, `em_execucao`: leituras do worker nas tabelas-base. A leitura do Web
  App, só pelas views e limitada ao cursor, é o `ReplayLeituraPostgres` abaixo.

`ReplayLeituraPostgres` — `ReplayReadRepository` (TNET3-10; cap. 2 §2.5.1 e §2.6.1, item 5; DEC-041, item 7;
RNF-014): consulta **só** as 5 views `security_barrier` da 0001/0001a (`v_replay_estado`, `v_replay_ativo`,
`v_amostras_liberadas`, `v_resultados_nos_liberados`, `v_resultados_ligacoes_liberados`), nunca as tabelas-base;
por isso funciona com o login do Web App (`aquagraph_app_login`, sem `SET ROLE`), que só tem SELECT nas views.
As views já filtram `sample_index <= cursor` (JOIN com `replay_runs`); nenhum método recebe um índice que as
contorne. Ordem determinística: amostras por índice; resultados por (índice, ID canônico `COLLATE "C"`).
"""

from collections.abc import Iterable, Sequence
import dataclasses
from datetime import datetime, timedelta

import psycopg
from psycopg import sql
import sqlalchemy as sa
from sqlalchemy.engine import Connection, Engine

from src.domain.replay import (
    AmostraLiberada, ConflitoRevisao, EstadoReproducao, PreparacaoNaoRegistrada, ReproducaoAtivaExistente,
    ReproducaoInexistente, ReproducaoJaRegistrada, ResultadoLigacaoLiberado, ResultadoNoLiberado,
    TransicaoReproducao,
)
from src.persistence.ports import (
    Transicao, conferir_transicao, filtros_leitura, motivo_transicao, tem_efeito,
)
from src.persistence.postgres import tabelas
from src.replay.clock import ReplayClock
from src.replay.preparacao import (
    AmostraPreparada, LinhaLigacaoPreparada, LinhaNoPreparada, PreparacaoInvalida, PreparacaoJaRegistrada,
    PreparacaoValidada,
)


VIOLACAO_UNICIDADE = "23505"
VIOLACAO_CHAVE_ESTRANGEIRA = "23503"
INDICE_UM_ATIVO = "replay_runs_um_ativo"          # índice único parcial da 0001 (DEC-042, item 4)
MICROSSEGUNDO = timedelta(microseconds=1)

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


# --------------------------------------------------------------------------------------------------
# ReplayRepository (TNET3-09)


def _exigir_instante(agora: datetime) -> datetime:
    if not isinstance(agora, datetime) or agora.utcoffset() is None:
        raise ValueError("agora deve ser datetime com timezone")
    return agora


class ReplayPostgres:
    """`ReplayRepository` sobre o PostgreSQL: `SELECT … FOR UPDATE` + `revision`, tudo numa transação."""

    def __init__(self, engine: Engine) -> None:
        if not isinstance(engine, Engine):
            raise TypeError("engine deve ser um sqlalchemy.engine.Engine (src/persistence/postgres/engine.py)")
        self._engine = engine

    @staticmethod
    def _instante(conexao: Connection, agora: datetime | None) -> datetime:
        if agora is not None:
            return _exigir_instante(agora)
        return conexao.execute(sa.select(sa.func.clock_timestamp())).scalar_one()   # relógio único (DEC-041)

    # -- escrita -------------------------------------------------------------------------------

    def criar(self, replay_id: str, preparation_id: str, *, solicitado_por: str,
              agora: datetime | None = None) -> EstadoReproducao:
        for valor, nome in ((replay_id, "replay_id"), (solicitado_por, "solicitado_por")):
            if not isinstance(valor, str) or not valor.strip():
                raise ValueError(f"{nome} deve ser texto não vazio")
        r, t = tabelas.replay_runs, tabelas.replay_transitions
        with self._engine.connect() as conexao:
            try:
                with conexao.begin():
                    instante = self._instante(conexao, agora)
                    conexao.execute(sa.insert(r).values(id=replay_id, preparation_id=preparation_id,
                                                        state="pendente"))
                    conexao.execute(sa.insert(t).values(replay_id=replay_id, revision=0, de=None, para="pendente",
                                                        em=instante, motivo=f"criada por {solicitado_por}"))
            except sa.exc.IntegrityError as erro:
                driver = _erro_do_driver(erro)
                sqlstate = getattr(driver, "sqlstate", None)
                restricao = driver.diag.constraint_name if driver is not None else None
                if sqlstate == VIOLACAO_UNICIDADE and restricao == INDICE_UM_ATIVO:
                    raise ReproducaoAtivaExistente(
                        f"já há uma reprodução ativa (DEC-042, item 4); {replay_id} não foi criada") from None
                if sqlstate == VIOLACAO_UNICIDADE:
                    raise ReproducaoJaRegistrada(
                        f"reprodução já registrada: {replay_id} (novo início exige novo ID)") from None
                if sqlstate == VIOLACAO_CHAVE_ESTRANGEIRA:
                    raise PreparacaoNaoRegistrada(f"preparação não registrada: {preparation_id}") from None
                raise
        estado = self.obter(replay_id)
        assert estado is not None
        return estado

    def aplicar(self, replay_id: str, transicao: Transicao, *, agora: datetime | None = None,
                motivo: str, tarefa_id: str | None = None) -> tuple[ReplayClock, tuple[int, ...]]:
        if not isinstance(motivo, str) or not motivo.strip():
            raise ValueError("motivo deve ser texto não vazio")
        r, p = tabelas.replay_runs, tabelas.hydraulic_preparations
        with self._engine.connect() as conexao, conexao.begin():
            linha = conexao.execute(
                sa.select(r.c.preparation_id, r.c.state, r.c.cursor, r.c.active_elapsed_us, r.c.last_real_at,
                          r.c.started_at, r.c.acceleration, r.c.revision, r.c.erro, p.c.sample_count,
                          p.c.sample_step_s)
                .join(p, p.c.id == r.c.preparation_id)
                .where(r.c.id == replay_id)
                .with_for_update(of=r)).one_or_none()
            if linha is None:
                raise ReproducaoInexistente(f"reprodução inexistente: {replay_id}")
            instante = self._instante(conexao, agora)            # depois do bloqueio
            atual = ReplayClock.reidratar(
                replay_id, linha.preparation_id, linha.sample_count, state=linha.state, cursor=linha.cursor,
                active_elapsed=linha.active_elapsed_us * MICROSSEGUNDO, last_real_at=linha.last_real_at,
                acceleration=linha.acceleration, sample_step_s=linha.sample_step_s, erro=linha.erro)
            novo, liberadas = transicao(atual, instante)
            liberadas = tuple(liberadas)
            conferir_transicao(atual, novo, liberadas)
            if not tem_efeito(atual, novo, liberadas):
                return atual, ()                                # sem efeito: nada gravado, revision igual
            if liberadas:
                conexao.execute(sa.insert(tabelas.replay_releases), [
                    {"replay_id": replay_id, "sample_index": indice, "preparation_id": linha.preparation_id,
                     "available_at": instante} for indice in liberadas])
            revisao = linha.revision + 1
            iniciou = linha.started_at is None and novo.cursor >= 0
            atualizadas = conexao.execute(
                sa.update(r).where(r.c.id == replay_id, r.c.revision == linha.revision).values(
                    state=novo.state, cursor=novo.cursor,
                    active_elapsed_us=novo.active_elapsed // MICROSSEGUNDO, last_real_at=novo.last_real_at,
                    started_at=instante if iniciou else linha.started_at, erro=novo.erro, revision=revisao,
                )).rowcount
            if atualizadas != 1:
                raise ConflitoRevisao(f"revision de {replay_id} mudou ({linha.revision}); nada foi gravado")
            if novo.state != atual.state:
                conexao.execute(sa.insert(tabelas.replay_transitions).values(
                    replay_id=replay_id, revision=revisao, de=atual.state, para=novo.state, em=instante,
                    motivo=motivo_transicao(motivo, tarefa_id)))
        return novo, liberadas

    # -- leitura do worker (tabelas-base) ------------------------------------------------------

    def obter(self, replay_id: str) -> EstadoReproducao | None:
        r, p, s = tabelas.replay_runs, tabelas.hydraulic_preparations, tabelas.hydraulic_samples
        consulta = (
            sa.select(r.c.id, r.c.preparation_id, p.c.scenario_id, p.c.network_sha256, r.c.state, r.c.cursor,
                      p.c.sample_count, r.c.started_at, r.c.last_real_at, r.c.revision, r.c.erro, s.c.simulated_at)
            .join(p, p.c.id == r.c.preparation_id)
            .outerjoin(s, sa.and_(s.c.preparation_id == r.c.preparation_id, s.c.sample_index == r.c.cursor))
            .where(r.c.id == replay_id))
        with self._engine.connect() as conexao:
            linha = conexao.execute(consulta).one_or_none()
        if linha is None:
            return None
        return EstadoReproducao(
            replay_id=linha.id, preparation_id=linha.preparation_id, scenario_id=linha.scenario_id,
            rede_versao=linha.network_sha256, state=linha.state, cursor=linha.cursor,
            sample_count=linha.sample_count, started_at=linha.started_at, last_real_at=linha.last_real_at,
            revision=linha.revision, erro=linha.erro, instante_simulado_cursor=linha.simulated_at)

    def liberacoes(self, replay_id: str) -> list[AmostraLiberada]:
        l, s = tabelas.replay_releases, tabelas.hydraulic_samples
        consulta = (
            sa.select(l.c.replay_id, l.c.sample_index, s.c.elapsed_s, s.c.simulated_at, l.c.available_at,
                      l.c.ingested_at, l.c.analyzed_at)
            .join(s, sa.and_(s.c.preparation_id == l.c.preparation_id, s.c.sample_index == l.c.sample_index))
            .where(l.c.replay_id == replay_id).order_by(l.c.sample_index))
        with self._engine.connect() as conexao:
            return [AmostraLiberada(**linha) for linha in conexao.execute(consulta).mappings()]

    def transicoes(self, replay_id: str) -> list[TransicaoReproducao]:
        t = tabelas.replay_transitions
        consulta = sa.select(t).where(t.c.replay_id == replay_id).order_by(t.c.revision)
        with self._engine.connect() as conexao:
            return [TransicaoReproducao(**linha) for linha in conexao.execute(consulta).mappings()]

    def em_execucao(self) -> list[str]:
        r = tabelas.replay_runs
        with self._engine.connect() as conexao:
            return list(conexao.execute(sa.select(r.c.id).where(r.c.state == "executando").order_by(r.c.id))
                        .scalars())


# --------------------------------------------------------------------------------------------------
# ReplayReadRepository (TNET3-10): só as views `security_barrier`, nunca as tabelas-base


def _view(nome: str, campos: Iterable[str]) -> sa.TableClause:
    """Referência leve a uma view da 0001/0001a (fora de `tabelas.py`, que espelha só as tabelas)."""
    return sa.table(nome, *(sa.column(campo) for campo in campos))


def _campos(tipo) -> tuple[str, ...]:
    return tuple(campo.name for campo in dataclasses.fields(tipo))


_CAMPOS_ESTADO = _campos(EstadoReproducao)
V_REPLAY_ESTADO = _view("v_replay_estado", _CAMPOS_ESTADO)
V_REPLAY_ATIVO = _view("v_replay_ativo", _CAMPOS_ESTADO)
V_AMOSTRAS_LIBERADAS = _view("v_amostras_liberadas", _campos(AmostraLiberada))
V_RESULTADOS_NOS = _view("v_resultados_nos_liberados", _campos(ResultadoNoLiberado))
V_RESULTADOS_LIGACOES = _view("v_resultados_ligacoes_liberados", _campos(ResultadoLigacaoLiberado))


class ReplayLeituraPostgres:
    """`ReplayReadRepository` sobre as views `security_barrier` (Web App: login `aquagraph_app_login`)."""

    def __init__(self, engine: Engine) -> None:
        if not isinstance(engine, Engine):
            raise TypeError("engine deve ser um sqlalchemy.engine.Engine (src/persistence/postgres/engine.py)")
        self._engine = engine

    def _linhas(self, consulta) -> list[dict]:
        with self._engine.connect() as conexao:
            return [dict(linha) for linha in conexao.execute(consulta).mappings()]

    def ativo(self) -> EstadoReproducao | None:
        linhas = self._linhas(sa.select(*V_REPLAY_ATIVO.c))
        return EstadoReproducao(**linhas[0]) if linhas else None

    def estado(self, replay_id: str) -> EstadoReproducao:
        linhas = self._linhas(sa.select(*V_REPLAY_ESTADO.c).where(V_REPLAY_ESTADO.c.replay_id == replay_id))
        if not linhas:
            raise ReproducaoInexistente(f"reprodução inexistente: {replay_id}")
        return EstadoReproducao(**linhas[0])

    def amostras_liberadas(self, replay_id: str) -> list[AmostraLiberada]:
        v = V_AMOSTRAS_LIBERADAS
        consulta = sa.select(*v.c).where(v.c.replay_id == replay_id).order_by(v.c.sample_index)
        return [AmostraLiberada(**linha) for linha in self._linhas(consulta)]

    def _resultados(self, view: sa.TableClause, coluna_id: str, replay_id: str,
                    indices: tuple[int, ...] | None, ids: tuple[str, ...] | None) -> list[dict]:
        consulta = sa.select(*view.c).where(view.c.replay_id == replay_id)
        if indices is not None:
            consulta = consulta.where(view.c.sample_index.in_(indices))
        if ids is not None:
            consulta = consulta.where(view.c[coluna_id].in_(ids))
        return self._linhas(consulta.order_by(view.c.sample_index, view.c[coluna_id].collate("C")))

    def resultados_nos(self, replay_id: str, *, indices: Sequence[int] | None = None,
                       nos: Sequence[str] | None = None) -> list[ResultadoNoLiberado]:
        indices, nos = filtros_leitura(indices, nos, nome_ids="nos")
        return [ResultadoNoLiberado(**linha)
                for linha in self._resultados(V_RESULTADOS_NOS, "no_id", replay_id, indices, nos)]

    def resultados_ligacoes(self, replay_id: str, *, indices: Sequence[int] | None = None,
                            ligacoes: Sequence[str] | None = None) -> list[ResultadoLigacaoLiberado]:
        indices, ligacoes = filtros_leitura(indices, ligacoes, nome_ids="ligacoes")
        return [ResultadoLigacaoLiberado(**linha)
                for linha in self._resultados(V_RESULTADOS_LIGACOES, "ligacao_id", replay_id, indices, ligacoes)]
