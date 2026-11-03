"""Auxiliares comuns dos testes (T00-12; ampliado em T00-18, TOP-04/05 e TUI-02).

Importado como `from apoio import …`, o que exige rodar por `discover -s tests` (cap. 2 §2.8.2);
um arquivo único roda com `-p`. Este arquivo não é um teste (o `discover` só carrega `test*.py`).

Conteúdo:
- `rastreia` — decorador de rastreio (cap. 2 §2.8.3; `docs/testing.md` §7.1) [T00-12];
- `contexto_memoria()` — `ContextoAplicacao` do perfil `memoria`, isolado do ambiente [T00-18]; com `cursor=`,
  já com a `reference-v1` importada e uma reprodução nesse cursor, sob o `RelogioAjustavel` [TUI-02];
- `contexto_demo()` — `ContextoAplicacao` do perfil `demo`, com o relógio de demonstração sob um `RelogioAjustavel`
  e `cursor=k` amostras já decorridas [DF-01];
- `fixture()` — resolve uma fixture do catálogo pelo papel `FX-nn` (DEC-037) [T00-18];
- `CasoUI` — base dos testes de UI com `AppTest`: limpa `st.cache_data`/`st.cache_resource` no `setUp` e abre o
  `src/ui/app.py` por caminho absoluto, com o contexto injetado em `session_state` (cap. 2 §2.8.2) [TUI-02];
- `CasoPostgres` e auxiliares do PostgreSQL local (`banco_pg`, `motivo_pg_indisponivel`, `pg_disponivel`,
  `migrar`, `remover_schema`, `contar_conexoes`) — banco `aquagraph_test`, schema temporário por classe,
  `NullPool` e `dispose()` (cap. 2 §2.6.7; DEC-026, itens 3, 4 e 6) [TOP-05].

`contexto_memoria`, `fixture` e os auxiliares do PostgreSQL importam `src`, `sqlalchemy` e `alembic` só
quando chamados: o `tools/matriz_ca.py` e o `test_matriz_ca` copiam este arquivo para pastas sem `src/`.
"""

import dataclasses
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import tempfile
import time
import unittest
import uuid


PADRAO_ALVO = re.compile(r"(?:CA-\d{3}|RNF-\d{3}|AGENTS-3\.[1-9])")
"""Alvos aceitos: `CA-NNN`, `RNF-NNN` e `AGENTS-3.x` (regras 1–9 do AGENTS.md §3).

Só o formato é conferido aqui. Se o alvo existe (ex.: `CA-999` não existe) é verificado pelo
`tools/matriz_ca.py` (T00-14), que o lista como "alvo inválido".
"""

PADRAO_TAREFA = re.compile(
    r"(?:T\d{2}|TNET3|TOP|TCV|TMOCK|TUI|TVAL)-\d{2}(?:\.[a-z])?"
)
"""IDs de tarefa do esquema de `docs/plano/05-marcos.md` §5.2 (ex.: `T04-06`, `TNET3-08`, `TOP-06.d`)."""


@dataclass(frozen=True)
class Rastreio:
    """Anotação gravada no teste por `@rastreia`: alvos verificados e tarefas que os entregam."""

    alvos: tuple[str, ...]
    tarefas: tuple[str, ...]


def _sem_repeticao(valores):
    return tuple(dict.fromkeys(valores))


def rastreia(*identificadores):
    """Anota um teste com os alvos que ele verifica e as tarefas que o criam.

    Forma canônica: `@rastreia("CA-007", "T04-06")` (primeiro o alvo, depois a tarefa). Também aceita
    vários alvos e várias tarefas, em qualquer ordem, como no protótipo do cap. 2 §2.3.3:
    `@rastreia("AGENTS-3.1", "AGENTS-3.2", "T00-12")`. Cada identificador é classificado pelo formato;
    um identificador que não é alvo nem tarefa, ou a ausência de alvo, é erro (ValueError) já na
    definição do teste. Decoradores empilhados acumulam a anotação.

    O teste não é embrulhado: a função devolvida é a mesma, com o atributo `rastreio` (`Rastreio`).
    O `tools/matriz_ca.py` (T00-14) lê os argumentos por `ast`, por isso eles devem ser literais.
    """
    alvos, tarefas, invalidos = [], [], []
    for identificador in identificadores:
        if not isinstance(identificador, str):
            raise TypeError(f"identificador de rastreio deve ser str, recebido {identificador!r}")
        if PADRAO_ALVO.fullmatch(identificador):
            alvos.append(identificador)
        elif PADRAO_TAREFA.fullmatch(identificador):
            tarefas.append(identificador)
        else:
            invalidos.append(identificador)
    if invalidos:
        raise ValueError(
            f"identificador de rastreio inválido: {', '.join(invalidos)} "
            "(alvos: CA-NNN, RNF-NNN, AGENTS-3.x; tarefas: Txx-yy, TNET3-xx, TOP-xx, TCV-xx, TMOCK-xx, TUI-xx, TVAL-xx)"
        )
    if not alvos:
        raise ValueError("@rastreia exige ao menos um alvo (CA-NNN, RNF-NNN ou AGENTS-3.x)")

    def decorar(teste):
        if not callable(teste):
            raise TypeError("@rastreia decora uma função de teste")
        anterior = getattr(teste, "rastreio", None) or Rastreio((), ())
        teste.rastreio = Rastreio(
            alvos=_sem_repeticao((*anterior.alvos, *alvos)),
            tarefas=_sem_repeticao((*anterior.tarefas, *tarefas)),
        )
        return teste

    return decorar


# --------------------------------------------------------------------------------------------------
# Contexto em memória e fixtures (T00-18; cap. 2 §2.2.5 e §2.6.7)

REPOSITORIO = Path(__file__).resolve().parents[2]
CATALOGO_FIXTURES = REPOSITORIO / "mocks" / "catalogo_fixtures.json"   # criado na TMOCK-01 (DEC-037)
PADRAO_FIXTURE = re.compile(r"FX-\d{2}")


class RelogioAjustavel:
    """Relógio injetado (com timezone): devolve `agora` até o teste avançá-lo com `avancar(**timedelta)`."""

    def __init__(self, inicio) -> None:
        self.agora = inicio

    def __call__(self):
        return self.agora

    def avancar(self, **intervalo):
        from datetime import timedelta

        self.agora += timedelta(**intervalo)
        return self.agora


SOLICITANTE_TESTE = "operador-teste"
INSTANCIA_WORKER_TESTE = "worker-teste-1"
_PREPARACOES: dict = {}                                    # preparação versionada carregada uma vez por processo


def preparacao_versionada(caminho):
    """`PreparacaoValidada` de `caminho` (a `reference-v1` versionada), carregada e validada uma vez por processo."""
    from src.replay.preparacao import carregar_preparacao

    chave = str(Path(caminho).resolve())
    if chave not in _PREPARACOES:
        _PREPARACOES[chave] = carregar_preparacao(Path(caminho))
    return _PREPARACOES[chave]


def sinal_do_worker(contexto, *, instancia=INSTANCIA_WORKER_TESTE):
    """Grava um sinal de vida de worker no instante do relógio do contexto (processamento `ativo`; TOP-15)."""
    agora = contexto.relogio()
    contexto.repos.heartbeats.beat("worker", instancia, agora, pid=1, host="teste", iniciado_em=agora)


def contexto_memoria(*, relogio=None, ambiente=None, cursor=None, worker_ativo=True):
    """`ContextoAplicacao` do perfil `memoria` (cap. 2 §2.6.7), sem banco e sem depender da máquina.

    A configuração vem só de `ambiente` (sobre os padrões abaixo), nunca de `os.environ` nem do
    `implement/.env`: `AQUAGRAPH_PERFIL=teste`, `AQUAGRAPH_PERSISTENCIA=memoria` e
    `AQUAGRAPH_DIR_DADOS` num diretório temporário (não é criado). `relogio` (padrão: UTC atual)
    é injetado nos repositórios. Sem `cursor`, os repositórios nascem vazios.

    `cursor=k` (TUI-02; cap. 2 §2.8.2: `contexto_memoria(cursor=24)`): importa a `reference-v1` versionada
    (`config.preparacao`, 169 amostras) e cria uma reprodução pelo `ReplayService`, com relógio injetado
    (`RelogioAjustavel` em 2026-11-03T12:00Z, se `relogio` não vier): `k = -1` deixa a execução `pendente`;
    `k >= 0` a inicia e libera até a amostra `k` (uma por minuto de relógio, como o tick do worker). O relógio fica
    parado em `início + k min`. `worker_ativo` grava um sinal de worker nesse instante (processamento `ativo`).
    """
    from src.bootstrap import agora_utc, criar_contexto
    from src.config import carregar_configuracao

    variaveis = {
        "AQUAGRAPH_PERFIL": "teste",
        "AQUAGRAPH_PERSISTENCIA": "memoria",
        "AQUAGRAPH_DIR_DADOS": str(Path(tempfile.gettempdir()) / "aquagraph-testes"),
        **(ambiente or {}),
    }
    sem_env = Path(tempfile.gettempdir()) / "aquagraph-testes-sem-env" / ".env"   # nunca existe
    config = carregar_configuracao(variaveis, sem_env)
    if cursor is None:
        return criar_contexto(config, relogio=relogio or agora_utc)

    from datetime import datetime, timezone
    from src.services.replay_service import ReplayService

    relogio = relogio or RelogioAjustavel(datetime(2026, 11, 3, 12, 0, tzinfo=timezone.utc))
    if not hasattr(relogio, "avancar"):
        raise TypeError("contexto_memoria(cursor=…) exige um relógio com avancar(**timedelta)")
    contexto = criar_contexto(config, relogio=relogio)
    preparacao = preparacao_versionada(config.preparacao)
    if not isinstance(cursor, int) or isinstance(cursor, bool) or not -1 <= cursor < preparacao.sample_count:
        raise ValueError(f"cursor deve estar entre -1 e {preparacao.sample_count - 1}")
    contexto.repos.preparacoes.importar(preparacao)
    servico = ReplayService(contexto.repos, relogio=relogio, regras=contexto.regras)
    replay_id = servico.criar(preparacao.id, solicitado_por=SOLICITANTE_TESTE)
    if cursor >= 0:
        servico.aplicar_controle(replay_id, "iniciar", solicitado_por=SOLICITANTE_TESTE)
        if cursor > 0:
            relogio.avancar(minutes=cursor)
            servico.liberar(replay_id)
        obtido = contexto.repos.replay.obter(replay_id).cursor
        if obtido != cursor:
            raise AssertionError(f"contexto_memoria: cursor {obtido}, esperado {cursor}")
    if worker_ativo:
        sinal_do_worker(contexto)
    return contexto


INICIO_DEMO_TESTE = (2026, 11, 3, 12, 0)                   # instante real (UTC) em que a demo dos testes inicia


def contexto_demo(*, relogio=None, ambiente=None, cursor=0):
    """`ContextoAplicacao` do perfil `demo` (DF-01; DEC-054), isolado do ambiente como `contexto_memoria`.

    A configuração vem só de `ambiente` (sobre `AQUAGRAPH_PERFIL=teste`, `AQUAGRAPH_PERSISTENCIA=demo` e
    `AQUAGRAPH_DIR_DADOS` temporário). O relógio de demonstração inicia na criação do contexto, no instante do
    `relogio` (padrão: `RelogioAjustavel` em 2026-11-03T12:00Z), e `cursor=k` avança o relógio `k` amostras
    (`k × AQUAGRAPH_DEMO_S_POR_AMOSTRA` s; nenhuma consulta é feita aqui). Os dados da demo (preparação, topologia e
    catálogo) ficam em cache por processo.
    """
    from datetime import datetime, timezone
    from src.bootstrap import criar_contexto
    from src.config import carregar_configuracao

    variaveis = {
        "AQUAGRAPH_PERFIL": "teste",
        "AQUAGRAPH_PERSISTENCIA": "demo",
        "AQUAGRAPH_DIR_DADOS": str(Path(tempfile.gettempdir()) / "aquagraph-testes"),
        **(ambiente or {}),
    }
    sem_env = Path(tempfile.gettempdir()) / "aquagraph-testes-sem-env" / ".env"   # nunca existe
    config = carregar_configuracao(variaveis, sem_env)
    relogio = relogio or RelogioAjustavel(datetime(*INICIO_DEMO_TESTE, tzinfo=timezone.utc))
    contexto = criar_contexto(config, relogio=relogio)
    if cursor:
        if not hasattr(relogio, "avancar"):
            raise TypeError("contexto_demo(cursor=…) exige um relógio com avancar(**timedelta)")
        relogio.avancar(seconds=cursor * config.demo_s_por_amostra)
    return contexto


def fixture(papel, *, catalogo=None):
    """Entrada do catálogo de fixtures com o papel `FX-nn` (DEC-037, item 6; cap. 3 §3.5.2).

    Os testes resolvem fixtures pelo papel, nunca por ID escrito à mão. O catálogo
    `mocks/catalogo_fixtures.json` é criado na TMOCK-01; até lá, chamar esta função é erro
    (FileNotFoundError), e não pulo: um teste que dependa de fixture não pode passar sem ela.
    Formato mínimo aceito (a TMOCK-01 o fixa e ajusta esta função, se preciso): uma lista de
    objetos com a chave `"id"` (`"FX-07"`), na raiz do JSON ou sob a chave `"fixtures"`.
    Devolve uma cópia do objeto da fixture; papel ausente do catálogo é KeyError.
    """
    if not isinstance(papel, str) or not PADRAO_FIXTURE.fullmatch(papel):
        raise ValueError(f"papel de fixture inválido: {papel!r} (esperado FX-nn; DEC-037)")
    caminho = Path(catalogo) if catalogo is not None else CATALOGO_FIXTURES
    if not caminho.is_file():
        raise FileNotFoundError(f"catálogo de fixtures ausente: {caminho} (criado na TMOCK-01; DEC-037)")
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    entradas = dados.get("fixtures") if isinstance(dados, dict) else dados
    if not isinstance(entradas, list):
        raise ValueError(f"{caminho}: esperado uma lista de fixtures (raiz ou chave 'fixtures')")
    achadas = [entrada for entrada in entradas if isinstance(entrada, dict) and entrada.get("id") == papel]
    if not achadas:
        raise KeyError(f"fixture {papel} ausente de {caminho}")
    if len(achadas) > 1:
        raise ValueError(f"fixture {papel} repetida em {caminho}")
    return json.loads(json.dumps(achadas[0]))


# --------------------------------------------------------------------------------------------------
# PostgreSQL local: banco de teste isolado e CasoPostgres (TOP-05; cap. 2 §2.6.7; DEC-026, itens 3, 4 e 6)
#
# - Configuração pelo `runtime.json` da instância e pelo `pgpass-processos.conf` (gravado por
#   `postgres_dev.ps1 -Action PrepararAcessos`), ambos em `%LOCALAPPDATA%\AquaGraph\PostgreSQL-17.11-5`,
#   fora do repositório; nunca o `pgpass.conf` do setup, que tem a senha do superusuário (o engine o recusa).
# - Banco `aquagraph_test` (`AQUAGRAPH_TESTE_DB_NOME`), criado por `tools/db_bootstrap.py`; nunca o
#   `aquagraph_dev`. Usuário `aquagraph_dev` (dono), perfil `teste` (`NullPool`).
# - Indisponível: `SkipTest` com o motivo; com `AQUAGRAPH_EXIGIR_PG=1`, falha. Nunca liga o servidor.

IMPLEMENT = Path(__file__).resolve().parents[1]
PASTA_POSTGRES_LOCAL = Path("AquaGraph") / "PostgreSQL-17.11-5"       # igual a src/config.py (DEC-026)
ARQUIVO_PGPASS_PROCESSOS = "pgpass-processos.conf"
SEM_ENV = Path(tempfile.gettempdir()) / "aquagraph-testes-sem-env" / ".env"   # nunca existe
PRAZO_CONEXOES_S = 10.0
_PADRAO_SCHEMA_TESTE = re.compile(r"t_[a-z0-9_]{1,20}_[0-9a-f]{8}")


def exigir_pg() -> bool:
    """`AQUAGRAPH_EXIGIR_PG=1`: teste de banco indisponível falha em vez de pular (DEC-026, item 3)."""
    return os.environ.get("AQUAGRAPH_EXIGIR_PG") == "1"


def pasta_postgres() -> Path | None:
    local = os.environ.get("LOCALAPPDATA")
    return Path(local) / PASTA_POSTGRES_LOCAL if local else None


def ler_runtime() -> dict:
    return json.loads((pasta_postgres() / "runtime.json").read_text(encoding="utf-8-sig"))


def linhas_pgpass(caminho: Path) -> list[tuple[str, str, str, str, str]]:
    """Campos de cada linha (host, porta, banco, usuário, senha), com os escapes da libpq (barra invertida).

    Nunca imprime o conteúdo: uma linha mal formada é erro sem o texto da linha.
    """
    linhas = []
    for linha in Path(caminho).read_text(encoding="utf-8-sig").splitlines():
        if not linha.strip() or linha.lstrip().startswith("#"):
            continue
        campos, atual, escape = [], [], False
        for caractere in linha:
            if escape:
                atual.append(caractere)
                escape = False
            elif caractere == "\\":
                escape = True
            elif caractere == ":" and len(campos) < 4:
                campos.append("".join(atual))
                atual = []
            else:
                atual.append(caractere)
        campos.append("".join(atual))
        if len(campos) != 5:
            raise ValueError(f"{Path(caminho).name}: linha com formato inesperado (conteúdo não exibido)")
        linhas.append(tuple(campos))
    return linhas


def banco_pg(*, nome=None, usuario=None, **ajustes):
    """`ConfiguracaoBanco` do perfil `teste` (NullPool), montada pelo `carregar_configuracao` real.

    `nome` padrão: o banco de teste (`AQUAGRAPH_TESTE_DB_NOME`, padrão `aquagraph_test`); `usuario`
    padrão: o do `runtime.json` (`aquagraph_dev`). `ajustes` vão para `dataclasses.replace`.
    """
    from src.config import carregar_configuracao

    runtime = ler_runtime()
    variaveis = {
        "AQUAGRAPH_PERFIL": "teste",
        "AQUAGRAPH_PERSISTENCIA": "postgres",
        "AQUAGRAPH_DB_HOST": str(runtime["host"]),
        "AQUAGRAPH_DB_PORTA": str(runtime["port"]),
        "AQUAGRAPH_DB_NOME": str(runtime["database"]),
        "AQUAGRAPH_DB_USUARIO": str(usuario or runtime["user"]),
        "PGPASSFILE": str(pasta_postgres() / ARQUIVO_PGPASS_PROCESSOS),
        "AQUAGRAPH_DIR_DADOS": str(Path(tempfile.gettempdir()) / "aquagraph-testes"),
    }
    if os.environ.get("AQUAGRAPH_TESTE_DB_NOME"):
        variaveis["AQUAGRAPH_TESTE_DB_NOME"] = os.environ["AQUAGRAPH_TESTE_DB_NOME"]
    configuracao = carregar_configuracao(variaveis, SEM_ENV)
    banco = dataclasses.replace(configuracao.banco, nome=nome or configuracao.banco_teste_nome)
    return dataclasses.replace(banco, **ajustes)


_MOTIVO_PG: list = []


def motivo_pg_indisponivel() -> str | None:
    """Por que o banco de teste não pode ser usado (None = disponível); memorizado no processo.

    Conecta uma vez no banco de teste com timeout de 2 s (`diagnosticar_conexao`), sem ligar o servidor.
    """
    if not _MOTIVO_PG:
        pasta = pasta_postgres()
        if pasta is None:
            motivo = "LOCALAPPDATA não definido"
        elif not (pasta / "runtime.json").is_file():
            motivo = f"runtime.json ausente em {pasta}"
        elif not (pasta / ARQUIVO_PGPASS_PROCESSOS).is_file():
            motivo = (f"{ARQUIVO_PGPASS_PROCESSOS} ausente em {pasta} "
                      "(execute tools/db_bootstrap.py e postgres_dev.ps1 -Action PrepararAcessos)")
        else:
            from src.persistence.postgres.engine import diagnosticar_conexao

            motivo = diagnosticar_conexao(banco_pg())
            if motivo is not None:
                motivo += " (banco de teste: tools/db_bootstrap.py e postgres_dev.ps1 -Action PrepararAcessos)"
        _MOTIVO_PG.append(motivo)
    return _MOTIVO_PG[0]


def pg_disponivel() -> bool:
    """True se o banco de teste aceita conexão (cap. 2 §2.6.7); resultado memorizado."""
    return motivo_pg_indisponivel() is None


def contar_conexoes(banco) -> int:
    """Conexões de cliente do usuário de login em `pg_stat_activity`, sem contar a do observador."""
    import sqlalchemy as sa
    from sqlalchemy.pool import NullPool

    from src.persistence.postgres.engine import url_conexao

    observador = sa.create_engine(url_conexao(banco), poolclass=NullPool,
                                  connect_args={"passfile": str(banco.pgpassfile), "connect_timeout": 3,
                                                "application_name": "aquagraph-observador"})
    try:
        with observador.connect() as conexao:
            return conexao.execute(sa.text(
                "SELECT count(*) FROM pg_stat_activity WHERE usename = session_user "
                "AND backend_type = 'client backend' AND pid <> pg_backend_pid()")).scalar_one()
    finally:
        observador.dispose()


def aguardar_conexoes(banco, esperado: int, prazo_s: float = PRAZO_CONEXOES_S) -> int:
    """Espera a contagem chegar a `esperado` (o backend sai pouco depois do cliente fechar)."""
    limite = time.monotonic() + prazo_s
    while True:
        atual = contar_conexoes(banco)
        if atual == esperado or time.monotonic() >= limite:
            return atual
        time.sleep(0.05)


def schema_temporario(nome: str) -> str:
    """`t_<nome>_<uuid8>` (cap. 2 §2.6.7): minúsculas, até 20 caracteres do nome."""
    base = re.sub(r"[^a-z0-9_]", "_", nome.lower())[:20] or "x"
    return f"t_{base}_{uuid.uuid4().hex[:8]}"


def config_alembic(banco, schema: str, *, script_location=None):
    """`alembic.config.Config` do `implement/alembic.ini`, com a `ConfiguracaoBanco` e o schema do teste."""
    from alembic.config import Config

    configuracao = Config(str(IMPLEMENT / "alembic.ini"))
    if script_location is not None:
        configuracao.set_main_option("script_location", str(script_location))
    configuracao.attributes["banco"] = banco
    configuracao.attributes["schema"] = schema
    configuracao.attributes["configurar_log"] = False
    return configuracao


def migrar(banco, schema: str, *, alvo: str = "head", script_location=None) -> None:
    """`alembic upgrade <alvo>` no `schema` (criado pelo `env.py` antes da tabela de versão)."""
    from alembic import command

    command.upgrade(config_alembic(banco, schema, script_location=script_location), alvo)


def remover_schema(banco, schema: str) -> None:
    """`DROP SCHEMA … CASCADE` de um schema temporário de teste (`t_…_<uuid8>`); recusa outros nomes."""
    import sqlalchemy as sa

    from src.persistence.postgres.engine import criar_engine

    if not _PADRAO_SCHEMA_TESTE.fullmatch(schema):
        raise ValueError(f"remover_schema só remove schemas temporários de teste: {schema!r}")
    engine = criar_engine(dataclasses.replace(banco, papel=None, sem_pool=True))
    try:
        with engine.begin() as conexao:
            conexao.execute(sa.text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
    finally:
        engine.dispose()


class CasoPostgres(unittest.TestCase):
    """Base dos testes de integração PostgreSQL (cap. 2 §2.6.7; DEC-026, itens 3, 4 e 6).

    `setUpClass`: confere a disponibilidade do banco de teste (pula com motivo ou falha com
    `AQUAGRAPH_EXIGIR_PG=1`), anota as conexões iniciais de `aquagraph_dev` e, com `criar_schema = True`
    (padrão), cria o schema `t_<classe>_<uuid8>` por `alembic upgrade head`; `cls.banco` passa a apontar
    para ele (`search_path`). `tearDownClass`: `DROP SCHEMA … CASCADE` e conferência de que as conexões
    voltaram ao número inicial. Por teste, `novo_engine(**ajustes)` cria engines que o `tearDown` descarta.
    """

    criar_schema = True

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        motivo = motivo_pg_indisponivel()
        if motivo is not None:
            if exigir_pg():
                raise AssertionError(f"PostgreSQL exigido (AQUAGRAPH_EXIGIR_PG=1) e indisponível: {motivo}")
            raise unittest.SkipTest(f"PostgreSQL indisponível em 127.0.0.1:55432: {motivo}")
        cls.runtime = ler_runtime()
        cls.banco = banco_pg()
        if cls.banco.nome == cls.runtime["database"]:
            raise AssertionError(f"testes usam o banco de teste, nunca {cls.runtime['database']} (cap. 2 §2.6.7)")
        cls.conexoes_iniciais = contar_conexoes(cls.banco)
        cls.schema = None
        if cls.criar_schema:
            schema = schema_temporario(cls.__name__)
            try:
                migrar(cls.banco, schema)
            except BaseException:
                remover_schema(cls.banco, schema)
                raise
            cls.schema = schema
            cls.banco = dataclasses.replace(cls.banco, schema=schema)

    @classmethod
    def tearDownClass(cls):
        try:
            if cls.schema is not None:
                remover_schema(cls.banco, cls.schema)
        finally:
            final = aguardar_conexoes(cls.banco, cls.conexoes_iniciais)
            super().tearDownClass()
        if final != cls.conexoes_iniciais:
            raise AssertionError(f"{cls.__name__}: conexões de {cls.banco.usuario} em pg_stat_activity: "
                                 f"{final}, esperado o número inicial {cls.conexoes_iniciais} (DEC-026, item 6)")

    def setUp(self):
        super().setUp()
        self.engines = []

    def tearDown(self):
        for engine in self.engines:                         # dispose() de todo engine criado no teste
            engine.dispose()
        super().tearDown()

    def novo_engine(self, **ajustes):
        """Engine (`criar_engine`) sobre `cls.banco` com `ajustes` (ex.: `papel=`, `sem_pool=False`)."""
        from src.persistence.postgres.engine import criar_engine

        engine = criar_engine(dataclasses.replace(self.banco, **ajustes))
        self.engines.append(engine)
        return engine


# --------------------------------------------------------------------------------------------------
# Testes de UI com AppTest (TUI-02; cap. 2 §2.8.2; cap. 4 §4.10; docs/testing.md §5.1)

APP_UI = IMPLEMENT / "src" / "ui" / "app.py"
PRAZO_APPTEST_S = 30


class CasoUI(unittest.TestCase):
    """Base dos testes de UI (perfil `memoria`, sem PostgreSQL).

    `setUp` limpa `st.cache_data` e `st.cache_resource`: o cache é global ao processo, e o AppTest roda todos os
    testes no mesmo processo. `app(contexto)` abre `src/ui/app.py` por caminho absoluto (caminhos relativos seriam
    resolvidos contra o arquivo de teste) e injeta o contexto em `session_state["_aquagraph_contexto"]`.
    """

    def setUp(self):
        super().setUp()
        import streamlit as st

        st.cache_data.clear()
        st.cache_resource.clear()

    def app(self, contexto=None):
        from streamlit.testing.v1 import AppTest

        at = AppTest.from_file(str(APP_UI), default_timeout=PRAZO_APPTEST_S)
        if contexto is not None:
            at.session_state["_aquagraph_contexto"] = contexto
        return at
