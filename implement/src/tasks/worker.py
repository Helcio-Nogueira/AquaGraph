"""TOP-06.a e TOP-06.b (cap. 2 §2.5.6, §2.1 e §2.6.7; `contracts/README.md` §5.4 v2; DEC-041, item 3; DEC-042;
CA-019, CA-037, CA-041): o worker da fila `AnalyticalTask`.

`Worker.run_once()` é um ciclo do laço de 1 s (cap. 2 §2.5.6):
1. heartbeat do processo — entra com a TOP-15 (`process_heartbeats`);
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

`run_forever` e o ponto de entrada (`python -m src.tasks.worker`, com o contexto da raiz de composição e o
`SubprocessExecutor`) ficam para os passos seguintes do M2 (TOP-06.d, TOP-15). Instantes da fila vêm do relógio
injetado (`relogio`); o do replay, do `ReplayService` em `recursos` (`relogio_replay=None`: relógio único do
repositório, DEC-041, item 2).
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging

from src.domain.tarefas import TIPOS_LEVES, AnalyticalTask, TransicaoTarefaInvalida, atraso_nova_tentativa
from src.persistence.ports import Relogio
from src.tasks.executor import EstadoExecucao, Executor, executar_handler, resumo_erro
from src.tasks.handlers import HANDLERS, Handler, RecursosTarefas, conferir_handlers, montar_recursos


LEVES = frozenset(TIPOS_LEVES)
LIMITE_LEVES_POR_CICLO = 100
"""Teto de tarefas leves por ciclo: a fila de leves não segura o laço para sempre (o resto fica para o próximo)."""
HEARTBEAT_PADRAO_S = 5.0                     # cap. 2 §2.5.8: AQUAGRAPH_WORKER_HEARTBEAT_S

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
        """Um ciclo: leves inline e em ordem, acompanhamento da pesada e, se ocioso, início de outra."""
        leves = self._executar_leves()
        pesada = self._acompanhar_pesada()
        iniciada = self._iniciar_pesada() if self._pesada is None else None
        return CicloWorker(leves=leves, pesada=pesada, pesada_iniciada=iniciada)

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
