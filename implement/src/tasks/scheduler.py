"""TOP-06.c, TOP-06.d e TOP-15 (cap. 2 §2.5.6, §2.1 e §2.7.3; DEC-013; DEC-027, item 3; DEC-041, item 3; DEC-026, item 6; CA-039,
CA-041): o agendador (`python -B -m src.tasks.scheduler`).

O agendador **só registra tarefas** (idempotentes por `chave_idempotencia`; a exceção é a liberação esgotada, abaixo);
quem executa é o worker. Não abre
navegador, não depende da UI e não é iniciado por ela (CA-039). Rotinas (`ROTINAS`):
- `liberacao_replay`, a cada 1 s: `ReplayService.registrar_liberacoes_devidas()` — para cada execução em
  `executando`, mede o índice devido sob o bloqueio da execução (sem gravar nada no replay) e, se ele passou do
  cursor, registra uma `liberacao_replay` (origem `agendador`, chave `replay:{id}:{indice_devido}`). O índice
  devido vem do banco: depois de um reinício, só o que falta é registrado; rodadas repetidas não multiplicam
  tarefas (DEC-041, item 3). Única escrita do agendador no replay (REV-M2.a, achado A4): se a tarefa da chave devida
  já terminou em `falhou`/`cancelada` sem liberar o índice, a execução vai para `falhou` (DEC-041, item 4b), porque
  nenhuma outra tarefa pode liberá-lo (a chave é a mesma) e ela ficaria em `executando` para sempre.
- `reconciliar_tarefas`, a cada 30 s: `TaskRepository.recover_abandoned(agora, prazo_abandono_s)` — tarefas
  `executando` sem heartbeat há `[worker] prazo_abandono_s` (30 s) voltam à fila ou, sem tentativas, `falhou`
  (CA-041). Cada uma vira um evento `tarefa.abandonada` no log (TOP-15).
- `sinal_de_vida`, a cada 5 s (TOP-15; cap. 2 §2.7.3): `HeartbeatRepository.beat("agendador", instancia, agora, …)`
  em `process_heartbeats` (`instancia` = `agendador-<máquina>-<pid>`). Não registra tarefa. Sem `repos.heartbeats`
  (repositórios parciais de teste), a rodada não faz nada.
As rotinas propostas `ingestao_mocks` e `priorizacao` (cap. 2 §2.5.6, "proposto, não validado") entram com as
fatias que criam os serviços e os handlers delas.

`criar_agendador(contexto)`: `BlockingScheduler` (APScheduler 3.11.3, DEC-027) em UTC, com `max_instances=1` e
`coalesce=True` em todas as rotinas, um executor de **uma** thread (as rotinas rodam uma de cada vez: cabem no pool
1/0 do agendador) e a primeira rodada de cada rotina já na partida. A exceção de uma rotina é registrada
(`agendador.rotina_falhou`) e não derruba o agendador; a próxima rodada tenta de novo.

Instância única **por schema** (DEC-027, item 3): antes de montar qualquer coisa, `executar` tenta o lock consultivo
`pg_try_advisory_lock(chave_trava(schema))` numa conexão dedicada (`TravaConsultivaPostgres`), mantida enquanto o
agendador roda. Outro agendador do mesmo schema ativo -> sai com **código 2 sem registrar nada** (nem monta os
repositórios). Schemas diferentes têm chaves diferentes (ex.: `aquagraph_capturas`, da ferramenta de capturas). Se o
processo cai, a conexão fecha e o servidor solta o lock. Lock perdido com o processo vivo (REV-M2.a, achado A5: a
conexão do lock caiu ou foi encerrada, e o servidor o soltou): a cada `INTERVALO_CONFERENCIA_TRAVA` (5 s, o do sinal de
vida) o job `conferir_trava` confere, na conexão do lock, que o lock ainda é desta sessão (`pg_locks`); se não for,
registra `agendador.trava_perdida`, para o agendador (`shutdown`) e `executar` sai com **3**, para que nunca haja dois
agendadores registrando no mesmo schema por mais que esse intervalo.

Orçamento de conexões (DEC-026, item 6; `ORCAMENTO_CONEXOES["agendador"] = 2`): o lock fica **dentro** das 2 —
repositórios num engine com pool 1/0 (`banco_do_agendador`) e o lock numa conexão dedicada sem pool
(`banco_da_trava`).

Camada "Processamento" (cap. 2 §2.3.1): este módulo não importa `sqlalchemy` nem `psycopg`; a `TravaConsultivaPostgres`
recebe da raiz de composição um engine já criado (só `connect()`, `exec_driver_sql`, `commit()` e `close()`).
`main()` monta a trava e o contexto pela fábrica `montar` (padrão `montar_pela_raiz`, TOP-06.d): o engine do lock
(`criar_engine_banco(banco_da_trava(...))`) e o contexto do perfil `postgres` (`criar_contexto` com
`banco_do_agendador`) vêm da raiz de composição (`src/bootstrap.py`), importada só dentro da montagem. O lançador
`tools/aquagraph_dev.ps1 -Componente agendador` sobe o processo com o usuário `aquagraph_dev` e o papel
`aquagraph_worker`.

Saída de `main()`: 0 = parado (Ctrl+C); 1 = configuração, montagem ou banco indisponível na partida (nada
registrado; o erro vai para o stderr e para o log, `agendador.falhou`); 2 = outro
agendador ativo no mesmo schema (nada registrado); 3 = lock consultivo perdido durante a execução (o agendador parou
sozinho; `agendador.trava_perdida`). Com `configurar_log=True` (o `python -m`), os logs do processo vão,
em JSON por linha, para o stdout e para `AQUAGRAPH_DIR_DADOS/logs/agendador-<pid>.log` (`src/observabilidade.py`,
TOP-15); os do APScheduler, só a partir de WARNING.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
import hashlib
import logging
import os
from pathlib import Path
import re
import socket
import sys
import threading
import time
from typing import Any, Protocol, runtime_checkable

from apscheduler.executors.pool import ThreadPoolExecutor
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger

from src.config import Configuracao, ConfiguracaoBanco, carregar_configuracao
from src.observabilidade import COMPONENTE_AGENDADOR, configurar_logs
from src.persistence.ports import HeartbeatRepository, Relogio, TaskRepository
from src.services.replay_service import ReplayService


PAPEL_AGENDADOR = "aquagraph_worker"          # cap. 2 §2.1: o agendador entra com o papel do worker
APLICACAO = "aquagraph-agendador"
APLICACAO_TRAVA = "aquagraph-agendador-trava"
PRAZO_ABANDONO_PADRAO_S = 30.0                # cap. 2 §2.5.6; AQUAGRAPH_TAREFA_PRAZO_ABANDONO_S
PREFIXO_CHAVE = "aquagraph:agendador:"
_IDENTIFICADOR = re.compile(r"[a-z_][a-z0-9_]{0,62}")
INTERVALO_CONFERENCIA_TRAVA = timedelta(seconds=5)   # o do sinal de vida (cap. 2 §2.7.3); REV-M2.a, achado A5
JOB_CONFERIR_TRAVA = "conferir_trava"

SAIDA_OK, SAIDA_ERRO, SAIDA_OUTRA_INSTANCIA, SAIDA_TRAVA_PERDIDA = 0, 1, 2, 3

log = logging.getLogger("aquagraph.agendador")


# -- rotinas ----------------------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class RecursosAgendador:
    """O que as rotinas usam, montado uma vez por processo sobre `contexto.repos`."""

    contexto: Any                      # ContextoAplicacao (src/bootstrap.py)
    replay: ReplayService
    fila: TaskRepository
    relogio: Relogio                   # instante de `recover_abandoned` (o mesmo relógio dos heartbeats)
    prazo_abandono: timedelta
    heartbeats: HeartbeatRepository | None = None      # TOP-15: sinal de vida do agendador
    instancia: str = ""                                # agendador-<máquina>-<pid>
    iniciado_em: datetime | None = None


def montar_recursos_agendador(contexto: Any, *, relogio_replay: Relogio | None = None) -> RecursosAgendador:
    """Serviços das rotinas sobre `contexto.repos` (`replay` e `tarefas`).

    `relogio_replay=None` (operação) deixa o instante do replay com o repositório — `clock_timestamp()` no PostgreSQL,
    relógio único (DEC-041, item 2). Os testes injetam um relógio.
    """
    repos = getattr(contexto, "repos", None)
    if getattr(repos, "replay", None) is None or getattr(repos, "tarefas", None) is None:
        raise TypeError("o agendador exige repos.replay (ReplayRepository) e repos.tarefas (TaskRepository)")
    relogio = getattr(contexto, "relogio", None)
    if not callable(relogio):
        raise TypeError("contexto.relogio deve ser chamável e devolver datetime com timezone")
    worker = getattr(getattr(contexto, "config", None), "worker", None)
    prazo = getattr(worker, "prazo_abandono_s", PRAZO_ABANDONO_PADRAO_S)
    return RecursosAgendador(
        contexto=contexto,
        replay=ReplayService(repos, relogio=relogio_replay, regras=getattr(contexto, "regras", None)),
        fila=repos.tarefas, relogio=relogio, prazo_abandono=timedelta(seconds=prazo),
        heartbeats=getattr(repos, "heartbeats", None), instancia=identificador_agendador(), iniciado_em=relogio())


def identificador_agendador() -> str:
    """`agendador-<máquina>-<pid>`: a instância do agendador em `process_heartbeats`."""
    return f"agendador-{socket.gethostname()}-{os.getpid()}"


def registrar_liberacoes(recursos: RecursosAgendador) -> list[str]:
    """Rotina `liberacao_replay`: IDs das `liberacao_replay` registradas agora (vazia se nada é devido)."""
    return [tarefa.id for tarefa in recursos.replay.registrar_liberacoes_devidas()]


def reconciliar_tarefas(recursos: RecursosAgendador) -> list[str]:
    """Rotina `reconciliar_tarefas`: IDs das tarefas abandonadas reconciliadas agora (CA-041)."""
    agora = recursos.relogio()
    if not isinstance(agora, datetime) or agora.utcoffset() is None:
        raise ValueError("o relógio do contexto deve devolver datetime com timezone")
    ids = recursos.fila.recover_abandoned(agora, recursos.prazo_abandono)
    for tarefa_id in ids:
        log.warning("tarefa abandonada reconciliada", extra={
            "evento": "tarefa.abandonada", "tarefa_id": tarefa_id,
            "prazo_abandono_s": recursos.prazo_abandono.total_seconds()})
    return ids


def registrar_sinal_de_vida(recursos: RecursosAgendador) -> list[str]:
    """Rotina `sinal_de_vida` (TOP-15): heartbeat do agendador em `process_heartbeats`. Não registra tarefa: devolve
    sempre a lista vazia (sem `repos.heartbeats`, não faz nada)."""
    if recursos.heartbeats is None:
        return []
    agora = recursos.relogio()
    if not isinstance(agora, datetime) or agora.utcoffset() is None:
        raise ValueError("o relógio do contexto deve devolver datetime com timezone")
    recursos.heartbeats.beat(COMPONENTE_AGENDADOR, recursos.instancia, agora, pid=os.getpid(),
                             host=socket.gethostname(), iniciado_em=recursos.iniciado_em or agora)
    return []


@dataclass(frozen=True, kw_only=True)
class Rotina:
    """Uma rotina periódica: nome (ID do job), intervalo e a função que registra tarefas (devolve os IDs)."""

    nome: str
    intervalo: timedelta
    funcao: Callable[[RecursosAgendador], list[str]]


ROTINAS: tuple[Rotina, ...] = (
    Rotina(nome="liberacao_replay", intervalo=timedelta(seconds=1), funcao=registrar_liberacoes),      # DEC-041
    Rotina(nome="reconciliar_tarefas", intervalo=timedelta(seconds=30), funcao=reconciliar_tarefas),   # CA-041
    Rotina(nome="sinal_de_vida", intervalo=timedelta(seconds=5), funcao=registrar_sinal_de_vida),      # TOP-15
)


def executar_rotina(rotina: Rotina, recursos: RecursosAgendador) -> list[str] | None:
    """Uma rodada da rotina. Devolve os IDs registrados/reconciliados, ou None se a rodada falhou (registrada no log;
    o agendador segue e a próxima rodada tenta de novo)."""
    inicio = time.monotonic()
    try:
        ids = list(rotina.funcao(recursos))
    except Exception as erro:                                # banco indisponível, erro de dados…: não derruba
        texto = " ".join(f"{type(erro).__name__}: {erro}".split())[:500]
        log.error("rotina do agendador falhou", extra={"evento": "agendador.rotina_falhou", "rotina": rotina.nome,
                                                       "erro": texto})
        return None
    duracao_ms = round((time.monotonic() - inicio) * 1000)
    (log.info if ids else log.debug)("rotina do agendador", extra={
        "evento": "agendador.rotina", "rotina": rotina.nome, "registradas": len(ids), "ids": ids,
        "duracao_ms": duracao_ms})
    return ids


def conferir_rotinas(rotinas: Sequence[Rotina]) -> tuple[Rotina, ...]:
    rotinas = tuple(rotinas)
    if not rotinas or not all(isinstance(rotina, Rotina) for rotina in rotinas):
        raise ValueError("rotinas deve ser uma sequência não vazia de Rotina")
    nomes = [rotina.nome for rotina in rotinas]
    if len(set(nomes)) != len(nomes):
        raise ValueError(f"rotinas com nome repetido: {nomes}")
    if any(rotina.intervalo <= timedelta(0) for rotina in rotinas):
        raise ValueError("o intervalo de cada rotina deve ser positivo")
    return rotinas


def criar_agendador(contexto: Any, *, recursos: RecursosAgendador | None = None,
                    rotinas: Sequence[Rotina] = ROTINAS, classe: type = BlockingScheduler):
    """`BlockingScheduler` com as `rotinas` (padrão `ROTINAS`), `max_instances=1` e `coalesce=True` (DEC-027).

    Uma thread executa as rotinas (uma de cada vez); a primeira rodada de cada rotina é na partida; uma rodada que
    atrasou roda uma vez só (`coalesce`), sem prazo de tolerância (`misfire_grace_time=None`). `classe` existe para
    os testes (ex.: `BackgroundScheduler`).
    """
    rotinas = conferir_rotinas(rotinas)
    recursos = recursos if recursos is not None else montar_recursos_agendador(contexto)
    agendador = classe(timezone=timezone.utc, executors={"default": ThreadPoolExecutor(max_workers=1)},
                       job_defaults={"max_instances": 1, "coalesce": True, "misfire_grace_time": None})
    partida = datetime.now(timezone.utc)
    for rotina in rotinas:
        agendador.add_job(executar_rotina, IntervalTrigger(seconds=rotina.intervalo.total_seconds(),
                                                           timezone=timezone.utc),
                          args=(rotina, recursos), id=rotina.nome, name=rotina.nome, max_instances=1,
                          coalesce=True, misfire_grace_time=None, next_run_time=partida)
    return agendador


# -- instância única por schema (lock consultivo) ---------------------------------------------


def chave_trava(schema: str) -> int:
    """Chave do lock consultivo do agendador no `schema`: os 8 primeiros bytes (com sinal, `bigint`) do SHA-256 de
    `aquagraph:agendador:<schema>`. Estável entre processos e versões; schemas diferentes, chaves diferentes."""
    if not isinstance(schema, str) or not _IDENTIFICADOR.fullmatch(schema):
        raise ValueError(f"schema inválido: {schema!r} (esperado [a-z_][a-z0-9_]*, até 63 caracteres)")
    resumo = hashlib.sha256(f"{PREFIXO_CHAVE}{schema}".encode("utf-8")).digest()
    return int.from_bytes(resumo[:8], "big", signed=True)


@runtime_checkable
class TravaInstancia(Protocol):
    """Instância única do agendador: `adquirir()` sem esperar (True = esta é a única); `conferir()` (True = a trava
    adquirida continua desta instância; chamada periodicamente enquanto o agendador roda); `liberar()` idempotente."""

    def adquirir(self) -> bool: ...

    def conferir(self) -> bool: ...

    def liberar(self) -> None: ...


class TravaConsultivaPostgres:
    """`pg_try_advisory_lock` de sessão numa conexão dedicada, mantida aberta enquanto o agendador roda.

    `engine`: engine SQLAlchemy criado pela raiz de composição (ou pelo teste) para esta trava, **sem pool**
    (`banco_da_trava`): fechar a conexão a fecha de verdade e o servidor solta o lock. Depois de adquirir, a
    transação é confirmada (a sessão não fica "idle in transaction"; o lock de sessão continua).

    `conferir()` (REV-M2.a, achado A5): na mesma conexão, procura em `pg_locks` o lock consultivo desta chave
    (`classid`/`objid` = metades alta e baixa da chave de 64 bits, `objsubid` 1) concedido ao próprio backend
    (`pg_backend_pid()`). Conexão caída ou encerrada (`pg_terminate_backend`), ou lock ausente -> False.
    """

    def __init__(self, engine: Any, schema: str) -> None:
        if not callable(getattr(engine, "connect", None)):
            raise TypeError("engine deve ter connect() (sqlalchemy.engine.Engine da raiz de composição)")
        self.schema = schema
        self.chave = chave_trava(schema)
        self._engine = engine
        self._conexao = None
        sem_sinal = self.chave & 0xFFFF_FFFF_FFFF_FFFF
        self._consulta_posse = (
            "SELECT EXISTS (SELECT 1 FROM pg_locks WHERE locktype = 'advisory' AND granted "
            f"AND pid = pg_backend_pid() AND classid::bigint = {sem_sinal >> 32:d} "
            f"AND objid::bigint = {sem_sinal & 0xFFFF_FFFF:d} AND objsubid = 1)")

    @property
    def adquirida(self) -> bool:
        return self._conexao is not None

    def adquirir(self) -> bool:
        if self._conexao is not None:
            return True
        conexao = self._engine.connect()
        try:
            obtida = bool(conexao.exec_driver_sql(f"SELECT pg_try_advisory_lock({self.chave:d})").scalar_one())
            conexao.commit()
        except BaseException:
            conexao.close()
            raise
        if not obtida:
            conexao.close()
            return False
        self._conexao = conexao
        return True

    def conferir(self) -> bool:
        conexao = self._conexao
        if conexao is None:
            return False
        try:
            mantida = bool(conexao.exec_driver_sql(self._consulta_posse).scalar_one())
            conexao.commit()
        except Exception:                                    # noqa: BLE001 — conexão caída: o servidor soltou o lock
            return False
        return mantida

    def liberar(self) -> None:
        conexao, self._conexao = self._conexao, None
        if conexao is None:
            return
        try:
            conexao.exec_driver_sql(f"SELECT pg_advisory_unlock({self.chave:d})")
            conexao.commit()
        except Exception as erro:                            # a conexão caiu: o servidor já soltou o lock
            log.warning("lock consultivo não liberado explicitamente", extra={
                "evento": "agendador.trava_nao_liberada", "schema": self.schema, "erro": type(erro).__name__})
        finally:
            conexao.close()


def banco_do_agendador(banco: ConfiguracaoBanco) -> ConfiguracaoBanco:
    """Banco dos repositórios do agendador: papel `aquagraph_worker` e pool 1/0 (DEC-026, item 6)."""
    return replace(banco, papel=PAPEL_AGENDADOR, pool_tamanho=1, pool_extra=0, sem_pool=False)


def banco_da_trava(banco: ConfiguracaoBanco) -> ConfiguracaoBanco:
    """Banco da conexão dedicada ao lock consultivo: papel `aquagraph_worker`, sem pool (1 conexão)."""
    return replace(banco, papel=PAPEL_AGENDADOR, sem_pool=True)


# -- processo ---------------------------------------------------------------------------------


def vigiar_trava(agendador: Any, trava: TravaInstancia, perdida: threading.Event,
                 intervalo: timedelta = INTERVALO_CONFERENCIA_TRAVA) -> None:
    """Job `conferir_trava` (REV-M2.a, achado A5): a cada `intervalo`, `trava.conferir()`; lock perdido -> evento
    `agendador.trava_perdida` (ERROR), `perdida` sinalizado e `shutdown(wait=False)` (o job roda na thread do executor
    do próprio agendador, que não pode esperar por si mesma). Uma exceção na conferência conta como lock perdido."""

    def conferir() -> None:
        if perdida.is_set():
            return
        try:
            mantida = trava.conferir()
        except Exception:                                    # noqa: BLE001 — sem como confirmar: para
            mantida = False
        if mantida:
            return
        perdida.set()
        log.error("lock consultivo do agendador perdido; agendador parado", extra={
            "evento": "agendador.trava_perdida", "schema": getattr(trava, "schema", None)})
        agendador.shutdown(wait=False)

    if not isinstance(intervalo, timedelta) or intervalo <= timedelta(0):
        raise ValueError("o intervalo da conferência da trava deve ser positivo")
    agendador.add_job(conferir, IntervalTrigger(seconds=intervalo.total_seconds(), timezone=timezone.utc),
                      id=JOB_CONFERIR_TRAVA, name=JOB_CONFERIR_TRAVA, max_instances=1, coalesce=True,
                      misfire_grace_time=None, next_run_time=datetime.now(timezone.utc) + intervalo)


def executar(trava: TravaInstancia, montar_contexto: Callable[[], Any], *,
             rotinas: Sequence[Rotina] = ROTINAS, classe: type = BlockingScheduler,
             relogio_replay: Relogio | None = None, ao_iniciar: Callable[[Any], None] | None = None,
             intervalo_trava: timedelta = INTERVALO_CONFERENCIA_TRAVA) -> int:
    """Roda o agendador até a parada (Ctrl+C, ou `shutdown()` do agendador entregue a `ao_iniciar`).

    Primeiro o lock: sem ele, sai com `SAIDA_OUTRA_INSTANCIA` (2) **sem montar o contexto nem registrar nada**. Com
    ele, monta o contexto, cria o agendador (com o job `conferir_trava` a cada `intervalo_trava`) e bloqueia em
    `start()`; ao parar, solta o lock. Lock perdido durante a execução -> o agendador para e sai com
    `SAIDA_TRAVA_PERDIDA` (3).
    """
    if not isinstance(trava, TravaInstancia):
        raise TypeError("trava deve satisfazer TravaInstancia (adquirir, conferir, liberar)")
    rotinas = conferir_rotinas(rotinas)
    if not trava.adquirir():
        log.warning("outro agendador ativo neste schema; nada registrado", extra={
            "evento": "agendador.outra_instancia", "schema": getattr(trava, "schema", None)})
        return SAIDA_OUTRA_INSTANCIA
    perdida = threading.Event()
    try:
        contexto = montar_contexto()
        recursos = montar_recursos_agendador(contexto, relogio_replay=relogio_replay)
        agendador = criar_agendador(contexto, recursos=recursos, rotinas=rotinas, classe=classe)
        vigiar_trava(agendador, trava, perdida, intervalo_trava)
        if ao_iniciar is not None:
            ao_iniciar(agendador)
        log.info("agendador iniciado", extra={"evento": "agendador.iniciado", "schema": getattr(trava, "schema", None),
                                              "rotinas": [rotina.nome for rotina in rotinas]})
        try:
            agendador.start()
        except (KeyboardInterrupt, SystemExit):
            log.info("parada pedida", extra={"evento": "agendador.parada_pedida"})
        finally:
            if agendador.running:
                agendador.shutdown(wait=True)
    finally:
        trava.liberar()
    log.info("agendador parado", extra={"evento": "agendador.parado"})
    return SAIDA_TRAVA_PERDIDA if perdida.is_set() else SAIDA_OK


MontagemAgendador = tuple[TravaInstancia, Callable[[], Any]]


def montar_pela_raiz(config: Configuracao) -> MontagemAgendador:
    """Montagem padrão do processo: a trava (engine sem pool, `banco_da_trava`) e o contexto (repositórios
    PostgreSQL com `banco_do_agendador`), ambos pela raiz de composição (TOP-06.d).

    Nada conecta aqui: a trava conecta em `adquirir()` e o contexto só é montado depois dela (`executar`). Papel
    `aquagraph_worker` nos dois; `application_name` `aquagraph-agendador` e `aquagraph-agendador-trava`.
    """
    if config.persistencia != "postgres" or config.banco is None:
        raise ValueError("o agendador exige AQUAGRAPH_PERSISTENCIA=postgres: a instância única por schema é um lock "
                         "consultivo do PostgreSQL (DEC-027, item 3)")
    from src.bootstrap import criar_contexto, criar_engine_banco   # raiz de composição: só no ponto de entrada

    trava = TravaConsultivaPostgres(criar_engine_banco(banco_da_trava(config.banco), aplicacao=APLICACAO_TRAVA),
                                    config.banco.schema)
    config_repos = replace(config, banco=banco_do_agendador(config.banco))
    return trava, lambda: criar_contexto(config_repos, papel=PAPEL_AGENDADOR, aplicacao=APLICACAO)


def main(*, ambiente=None, arquivo_env: Path | None = None,
         montar: Callable[[Configuracao], MontagemAgendador] | None = None, configurar_log: bool = False) -> int:
    """`python -B -m src.tasks.scheduler`: configuração do processo -> logs (`configurar_log`) -> trava e contexto
    (`montar`) -> `executar`. `configurar_log=True` (o ponto de entrada): JSON por linha no stdout e em
    `AQUAGRAPH_DIR_DADOS/logs/agendador-<pid>.log` (TOP-15)."""
    try:
        config = carregar_configuracao(ambiente, arquivo_env)
        if configurar_log:
            configurar_logs(COMPONENTE_AGENDADOR, diretorio_logs=Path(config.dir_dados) / "logs",
                            nivel=config.log.nivel, formato=config.log.formato)
            logging.getLogger("apscheduler").setLevel(logging.WARNING)
        trava, montar_contexto = (montar or montar_pela_raiz)(config)
    except (ValueError, TypeError, NotImplementedError, OSError) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return SAIDA_ERRO
    try:
        codigo = executar(trava, montar_contexto)
    except Exception as erro:                                # banco indisponível na partida, papel sem acesso…
        texto = " ".join(f"{type(erro).__name__}: {erro}".split())[:500]
        log.error("agendador não iniciou", extra={"evento": "agendador.falhou", "erro": texto})
        print(f"erro: o agendador não iniciou: {texto}", file=sys.stderr)
        return SAIDA_ERRO
    if codigo == SAIDA_OUTRA_INSTANCIA:
        print(f"outro agendador já está ativo no schema {getattr(trava, 'schema', '?')}; nada foi registrado",
              file=sys.stderr)
    elif codigo == SAIDA_TRAVA_PERDIDA:
        print(f"o lock consultivo do agendador no schema {getattr(trava, 'schema', '?')} foi perdido (conexão do lock "
              "caída ou encerrada); o agendador parou para não rodar junto com outro", file=sys.stderr)
    return codigo


if __name__ == "__main__":
    sys.exit(main(configurar_log=True))
