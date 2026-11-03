"""TOP-06.a, TOP-06.b, TOP-06.d e TOP-15 (cap. 2 §2.5.6, §2.1 e §2.6.7; `contracts/README.md` §5.4 v2; DEC-041, item 3; DEC-042;
CA-019, CA-037, CA-041): o worker da fila `AnalyticalTask`.

`Worker.run_once()` é um ciclo do laço de 1 s (cap. 2 §2.5.6):
1. sinal de vida do processo (TOP-15; cap. 2 §2.7.3): `HeartbeatRepository.beat("worker", executor_id, agora, …)`
   em `process_heartbeats` no primeiro ciclo e depois a cada `heartbeat_s` (5 s). É por ele que
   `ReplayService.estado_operacional()` decide se o processamento está `ativo` ou `indisponivel` (CA-042). Um sinal
   que falha (ex.: banco indisponível) é registrado (`processo.sinal_falhou`) e tentado de novo no ciclo seguinte,
   sem impedir o resto do ciclo; sem `repos.heartbeats` (repositórios parciais de teste), o passo é pulado;
2. tarefas **leves** do replay (`controle_replay`, `liberacao_replay`): reivindicadas uma a uma com
   `TaskRepository.claim(executor_id, agora, TIPOS_LEVES)`, na ordem da fila (prioridade, antiguidade, ID), e
   executadas **inline**, no processo principal, uma depois da outra, até a fila de leves esvaziar (no máximo
   `limite_leves_por_ciclo`). Cada uma termina em `complete` ou em `fail` — com nova tentativa
   (`atraso_nova_tentativa`: 10 s × 2ⁿ⁻¹) para erro temporário, sem nova tentativa para `ErroDefinitivo`;
3. tarefa **pesada** em curso no executor: limite de execução (TOP-06.b: `TaskRepository.limite_execucao_s`,
   lido ao iniciar e medido com o relógio do worker; estourado -> `executor.interromper()` — no
   `SubprocessExecutor`, `terminate()`/`kill()` do filho e filho novo — e falha temporária, com backoff),
   heartbeat da tarefa (a cada `heartbeat_s`; recusado = a tarefa foi reconciliada como abandonada e o executor é
   interrompido), conclusão ou falha com backoff (inclusive a queda do filho, que o executor informa como falha);
4. se não há pesada em curso: reivindica uma (só dos tipos com handler que não são leves) e a inicia no executor.

Garantia: pelo menos uma vez. Se a tarefa foi reconciliada como abandonada enquanto rodava, `complete`/`fail` são
recusados (`TransicaoTarefaInvalida`): o worker registra a posse perdida e segue; os efeitos do replay são
idempotentes (nova execução do mesmo tick ou comando não grava nada de novo).

Instantes da fila vêm do relógio injetado (`relogio`); o do replay, do `ReplayService` em `recursos`
(`relogio_replay=None`: relógio único do repositório, DEC-041, item 2).

Processo (TOP-06.d): `run_forever(parar)` repete `run_once` a cada `intervalo_s` (DEC-017: 1 s) até `parar` ser
sinalizado ou um Ctrl+C; um ciclo que falha (ex.: banco indisponível) é registrado (`worker.ciclo_falhou`) e o laço
segue. `main()` (`python -B -m src.tasks.worker`) monta o worker pela fábrica `montar` — padrão `montar_pela_raiz`:
contexto do perfil `postgres` da raiz de composição com o papel `aquagraph_worker` (`application_name`
`aquagraph-worker`) e o `SubprocessExecutor` com os logs do filho em `AQUAGRAPH_DIR_DADOS/logs`. Saída: 0 = parado;
1 = configuração ou montagem impossível (nada reivindicado). Com `configurar_log=True` (o `python -m`), os logs do
processo vão, em JSON por linha, para o stdout e para `AQUAGRAPH_DIR_DADOS/logs/worker-<pid>.log`
(`src/observabilidade.py`, TOP-15). O lançador `tools/aquagraph_dev.ps1 -Componente worker` sobe o processo com o
usuário `aquagraph_dev`.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
import os
from pathlib import Path
import socket
import sys
import threading
import time

from src.config import Configuracao, carregar_configuracao
from src.domain.tarefas import TIPOS_LEVES, AnalyticalTask, TransicaoTarefaInvalida, atraso_nova_tentativa
from src.observabilidade import COMPONENTE_WORKER, configurar_logs
from src.persistence.ports import Relogio
from src.tasks.executor import EstadoExecucao, Executor, SubprocessExecutor, executar_handler, resumo_erro
from src.tasks.handlers import HANDLERS, Handler, RecursosTarefas, conferir_handlers, montar_recursos


LEVES = frozenset(TIPOS_LEVES)
LIMITE_LEVES_POR_CICLO = 100
"""Teto de tarefas leves por ciclo: a fila de leves não segura o laço para sempre (o resto fica para o próximo)."""
HEARTBEAT_PADRAO_S = 5.0                     # cap. 2 §2.5.8: AQUAGRAPH_WORKER_HEARTBEAT_S
PAPEL_WORKER = "aquagraph_worker"            # cap. 2 §2.1 e §2.6.4; DEC-026
APLICACAO = "aquagraph-worker"               # application_name das conexões do worker
SAIDA_OK, SAIDA_ERRO = 0, 1

log = logging.getLogger("aquagraph.worker")


@dataclass(frozen=True, kw_only=True)
class TarefaProcessada:
    """Desfecho gravado de uma tarefa neste ciclo: `concluida`, `aguardando_nova_tentativa`, `falhou` ou
    `posse_perdida` (reconciliada como abandonada por outro processo; nada gravado por este worker)."""

    tarefa_id: str
    tipo: str
    estado: str
    tentativas: int
    erro: str | None = None
    resultado_ref: str | None = None


@dataclass(frozen=True, kw_only=True)
class CicloWorker:
    """O que um `run_once` fez: as leves na ordem executada, o desfecho da pesada e a pesada iniciada."""

    leves: tuple[TarefaProcessada, ...] = ()
    pesada: TarefaProcessada | None = None
    pesada_iniciada: str | None = None

    @property
    def ocioso(self) -> bool:
        return not self.leves and self.pesada is None and self.pesada_iniciada is None


class Worker:
    """Executor da fila num processo (papel `aquagraph_worker`). Uma instância por processo."""

    def __init__(self, contexto, executor: Executor, *, executor_id: str, relogio: Relogio,
                 intervalo_s: float = 1.0, recursos: RecursosTarefas | None = None,
                 handlers: Mapping[str, Handler] = HANDLERS,
                 limite_leves_por_ciclo: int = LIMITE_LEVES_POR_CICLO) -> None:
        if not isinstance(executor_id, str) or not executor_id.strip():
            raise ValueError("executor_id deve ser texto não vazio")
        if not callable(relogio):
            raise TypeError("relogio deve ser chamável e devolver datetime com timezone")
        if not isinstance(executor, Executor):
            raise TypeError("executor deve satisfazer o protocolo Executor (src/tasks/executor.py)")
        if type(limite_leves_por_ciclo) is not int or limite_leves_por_ciclo < 1:
            raise ValueError("limite_leves_por_ciclo deve ser inteiro positivo")
        if not isinstance(intervalo_s, (int, float)) or intervalo_s <= 0:
            raise ValueError("intervalo_s deve ser positivo")
        self._contexto = contexto
        self._fila = contexto.repos.tarefas
        self._executor = executor
        self._executor_id = executor_id
        self._relogio = relogio
        self.intervalo_s = float(intervalo_s)
        self._recursos = recursos if recursos is not None else montar_recursos(contexto)
        self._handlers = conferir_handlers(handlers)
        self._pesados = frozenset(self._handlers) - LEVES
        self._limite_leves = limite_leves_por_ciclo
        worker = getattr(getattr(contexto, "config", None), "worker", None)
        self._heartbeat = timedelta(seconds=getattr(worker, "heartbeat_s", HEARTBEAT_PADRAO_S))
        self._sinais = getattr(getattr(contexto, "repos", None), "heartbeats", None)   # TOP-15
        self._iniciado_em: datetime | None = None
        self._ultimo_sinal: datetime | None = None
        self._pesada: AnalyticalTask | None = None
        self._ultimo_heartbeat: datetime | None = None
        self._inicio_pesada: datetime | None = None
        self._limite_pesada: timedelta | None = None

    @property
    def executor_id(self) -> str:
        return self._executor_id

    @property
    def pesada_em_curso(self) -> str | None:
        return None if self._pesada is None else self._pesada.id

    def _agora(self) -> datetime:
        agora = self._relogio()
        if not isinstance(agora, datetime) or agora.utcoffset() is None:
            raise ValueError("o relógio injetado deve devolver datetime com timezone")
        return agora

    # -- ciclo ---------------------------------------------------------------------------------

    def run_once(self) -> CicloWorker:
        """Um ciclo: sinal de vida, leves inline e em ordem, acompanhamento da pesada e, se ocioso, início de outra."""
        self._sinal_de_vida()
        leves = self._executar_leves()
        pesada = self._acompanhar_pesada()
        iniciada = self._iniciar_pesada() if self._pesada is None else None
        return CicloWorker(leves=leves, pesada=pesada, pesada_iniciada=iniciada)

    def run_forever(self, parar: threading.Event | None = None) -> None:
        """Laço do processo: `run_once` a cada `intervalo_s` até `parar` ser sinalizado (ou um Ctrl+C, que sobe para
        quem chamou). Um ciclo que levanta exceção é registrado (`worker.ciclo_falhou`) e o laço segue: a tarefa
        afetada é reconciliada pelo agendador se ficar sem heartbeat (CA-041)."""
        parar = parar if parar is not None else threading.Event()
        log.info("worker iniciado", extra={"evento": "worker.iniciado", "executor_id": self._executor_id,
                                           "intervalo_s": self.intervalo_s})
        while not parar.is_set():
            inicio = time.monotonic()
            try:
                self.run_once()
            except Exception as erro:                        # banco indisponível etc.: não derruba o processo
                log.error("ciclo do worker falhou", extra={"evento": "worker.ciclo_falhou",
                                                           "executor_id": self._executor_id,
                                                           "erro": resumo_erro(erro)})
            parar.wait(max(0.0, self.intervalo_s - (time.monotonic() - inicio)))

    def _sinal_de_vida(self) -> None:
        """Passo 1 do ciclo (TOP-15): heartbeat do processo no primeiro ciclo e depois a cada `heartbeat_s`."""
        if self._sinais is None:
            return
        agora = self._agora()
        if self._ultimo_sinal is not None and agora - self._ultimo_sinal < self._heartbeat:
            return
        if self._iniciado_em is None:
            self._iniciado_em = agora
        try:
            self._sinais.beat(COMPONENTE_WORKER, self._executor_id, agora, pid=os.getpid(), host=socket.gethostname(),
                              iniciado_em=self._iniciado_em)
        except Exception as erro:                            # não impede o ciclo; tenta de novo no próximo
            log.warning("sinal de vida não registrado", extra={"evento": "processo.sinal_falhou",
                                                               "executor_id": self._executor_id,
                                                               "erro": resumo_erro(erro)})
            return
        self._ultimo_sinal = agora

    def _executar_leves(self) -> tuple[TarefaProcessada, ...]:
        processadas: list[TarefaProcessada] = []
        for _ in range(self._limite_leves):
            tarefa = self._fila.claim(self._executor_id, self._agora(), LEVES)
            if tarefa is None:
                break
            processadas.append(self._gravar(tarefa, executar_handler(self._handlers, self._recursos, tarefa)))
        return tuple(processadas)

    def _acompanhar_pesada(self) -> TarefaProcessada | None:
        tarefa = self._pesada
        if tarefa is None:
            return None
        estado = self._executor.consultar()
        if estado.situacao == "executando":
            agora = self._agora()
            if self._limite_pesada is not None and agora - self._inicio_pesada > self._limite_pesada:
                return self._limite_excedido(tarefa)
            if agora - self._ultimo_heartbeat < self._heartbeat:
                return None
            if self._fila.heartbeat(tarefa.id, self._executor_id, agora):
                self._ultimo_heartbeat = agora
                return None
            self._executor.interromper()                     # reconciliada como abandonada: outro a retoma
            return self._perdida(tarefa, "heartbeat recusado")
        if estado.situacao == "ocioso":                      # o executor não tem mais a tarefa
            return self._perdida(tarefa, "executor ocioso sem entregar resultado")
        return self._gravar(tarefa, estado)

    def _iniciar_pesada(self) -> str | None:
        if not self._pesados:
            return None
        agora = self._agora()
        tarefa = self._fila.claim(self._executor_id, agora, self._pesados)
        if tarefa is None:
            return None
        self._pesada, self._ultimo_heartbeat, self._inicio_pesada = tarefa, agora, agora
        try:
            limite = self._fila.limite_execucao_s(tarefa.id)      # [tarefas] limite_s, gravado no registro
            self._limite_pesada = None if limite is None else timedelta(seconds=limite)
            self._executor.iniciar(tarefa)
        except Exception as erro:                            # não iniciou: falha temporária, com backoff
            self._gravar(tarefa, EstadoExecucao(situacao="falhou", tarefa_id=tarefa.id,
                                                erro=f"executor não iniciou: {resumo_erro(erro)}"))
            return None
        log.info("tarefa pesada iniciada", extra={"evento": "tarefa.iniciada", "tarefa_id": tarefa.id,
                                                  "tipo": tarefa.tipo, "executor_id": self._executor_id})
        return tarefa.id

    def _limite_excedido(self, tarefa: AnalyticalTask) -> TarefaProcessada:
        """Limite de execução estourado: interrompe o executor (kill do filho e filho novo) e grava falha temporária
        — nova tentativa com backoff enquanto houver tentativas (cap. 2 §2.5.6)."""
        segundos = int(self._limite_pesada.total_seconds())
        self._executor.interromper()
        log.warning("limite de execução excedido", extra={"evento": "tarefa.limite_excedido", "tarefa_id": tarefa.id,
                                                          "tipo": tarefa.tipo, "limite_s": segundos})
        return self._gravar(tarefa, EstadoExecucao(situacao="falhou", tarefa_id=tarefa.id,
                                                   erro=f"limite de execução excedido ({segundos} s)"))

    # -- gravação do desfecho ---------------------------------------------------------------------

    def _perdida(self, tarefa: AnalyticalTask, motivo: str) -> TarefaProcessada:
        if self._pesada is not None and self._pesada.id == tarefa.id:
            self._pesada = None
        log.warning("posse da tarefa perdida", extra={"evento": "tarefa.posse_perdida", "tarefa_id": tarefa.id,
                                                      "tipo": tarefa.tipo, "motivo": motivo})
        return TarefaProcessada(tarefa_id=tarefa.id, tipo=tarefa.tipo, estado="posse_perdida",
                                tentativas=tarefa.tentativas, erro=motivo)

    def _gravar(self, tarefa: AnalyticalTask, estado: EstadoExecucao) -> TarefaProcessada:
        """Grava o desfecho na fila: `complete`, ou `fail` com nova tentativa (temporário) ou sem (definitivo)."""
        if self._pesada is not None and self._pesada.id == tarefa.id:
            self._pesada = None
        agora = self._agora()
        try:
            if estado.situacao == "concluida":
                gravada = self._fila.complete(tarefa.id, self._executor_id, agora,
                                              resultado_ref=estado.resultado.resultado_ref,
                                              artefato_ref=estado.resultado.artefato_ref)
            else:
                nova = None if estado.definitivo else agora + atraso_nova_tentativa(tarefa.tentativas)
                gravada = self._fila.fail(tarefa.id, self._executor_id, agora, erro_resumido=estado.erro,
                                          log_ref=None, nova_tentativa_em=nova)
        except TransicaoTarefaInvalida as erro:              # reconciliada enquanto rodava: outro a retoma
            return self._perdida(tarefa, str(erro))
        evento = {"concluida": "tarefa.concluida", "falhou": "tarefa.falhou"}.get(gravada.estado,
                                                                                  "tarefa.nova_tentativa")
        (log.info if gravada.estado == "concluida" else log.warning)(
            "tarefa processada", extra={"evento": evento, "tarefa_id": gravada.id, "tipo": gravada.tipo,
                                        "tentativas": gravada.tentativas, "erro": gravada.erro_resumido})
        return TarefaProcessada(tarefa_id=gravada.id, tipo=gravada.tipo, estado=gravada.estado,
                                tentativas=gravada.tentativas, erro=gravada.erro_resumido,
                                resultado_ref=gravada.resultado_ref)


# -- processo (TOP-06.d) --------------------------------------------------------------------------


MontagemWorker = tuple[Worker, Callable[[], None]]
"""O worker pronto e a função que libera o que a montagem criou (filho do executor, engine)."""


def identificador_executor() -> str:
    """`worker-<máquina>-<pid>`: identifica o processo nas tarefas que ele reivindica (`executor_id`)."""
    return f"worker-{socket.gethostname()}-{os.getpid()}"


def montar_pela_raiz(config: Configuracao) -> MontagemWorker:
    """Montagem padrão do processo: contexto do perfil `postgres` (papel `aquagraph_worker`) e `SubprocessExecutor`.

    O filho do executor é outro processo e só enxerga a fila numa persistência compartilhada; no perfil `memoria` o
    worker roda dentro do processo de teste, com o `InlineExecutor` (cap. 2 §2.6.7), e não como processo.
    """
    if config.persistencia != "postgres" or config.banco is None:
        raise ValueError("o worker exige AQUAGRAPH_PERSISTENCIA=postgres: o processo filho do executor só enxerga a "
                         "fila numa persistência compartilhada (no perfil memoria, use o InlineExecutor nos testes)")
    from src.bootstrap import agora_utc, criar_contexto   # raiz de composição: só no ponto de entrada (§2.3.1)

    contexto = criar_contexto(config, papel=PAPEL_WORKER, aplicacao=APLICACAO)
    executor = SubprocessExecutor(diretorio_logs=Path(config.dir_dados) / "logs")
    try:
        worker = Worker(contexto, executor, executor_id=identificador_executor(), relogio=agora_utc,
                        intervalo_s=config.worker.intervalo_s)
    except BaseException:
        executor.encerrar()
        raise

    def encerrar() -> None:
        try:
            executor.encerrar()
        finally:
            fechar = getattr(contexto.repos, "fechar", None)
            if callable(fechar):
                fechar()

    return worker, encerrar


def main(*, ambiente=None, arquivo_env: Path | None = None,
         montar: Callable[[Configuracao], MontagemWorker] | None = None,
         parar: threading.Event | None = None, configurar_log: bool = False) -> int:
    """`python -B -m src.tasks.worker`: configuração do processo -> logs (`configurar_log`) -> worker (`montar`) ->
    `run_forever` até Ctrl+C (ou `parar`). Ao sair, encerra o filho do executor e descarta o engine.

    `configurar_log=True` (o ponto de entrada): JSON por linha no stdout e em `AQUAGRAPH_DIR_DADOS/logs/worker-<pid>.log`
    (`configurar_logs`, TOP-15), com o nível e o formato de `AQUAGRAPH_LOG_NIVEL`/`AQUAGRAPH_LOG_FORMATO`."""
    try:
        config = carregar_configuracao(ambiente, arquivo_env)
        if configurar_log:
            configurar_logs(COMPONENTE_WORKER, diretorio_logs=Path(config.dir_dados) / "logs",
                            nivel=config.log.nivel, formato=config.log.formato)
        worker, encerrar = (montar or montar_pela_raiz)(config)
    except (ValueError, TypeError, NotImplementedError, OSError) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return SAIDA_ERRO
    try:
        worker.run_forever(parar)
    except KeyboardInterrupt:
        log.info("parada pedida", extra={"evento": "worker.parada_pedida", "executor_id": worker.executor_id})
    finally:
        encerrar()
    log.info("worker parado", extra={"evento": "worker.parado", "executor_id": worker.executor_id})
    return SAIDA_OK


if __name__ == "__main__":
    sys.exit(main(configurar_log=True))
