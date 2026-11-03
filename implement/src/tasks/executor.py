"""TOP-06.a (cap. 2 §2.5.6 e §2.6.7): executores da tarefa **pesada** do worker.

- `Executor` (protocolo): `iniciar(tarefa)`, `consultar() -> EstadoExecucao` e `interromper()`. O worker inicia no
  máximo uma tarefa pesada por vez e a acompanha a cada ciclo (heartbeat, conclusão ou falha).
- `InlineExecutor`: executa o handler no **mesmo processo**, de forma síncrona, dentro de `iniciar` (testes e
  perfil `memoria`, cap. 2 §2.6.7). O resultado fica guardado até o próximo `consultar`.
- `SubprocessExecutor` (processo filho `spawn` reutilizável, `Pipe`, limite de execução e kill) é da TOP-06.b.

`consultar` entrega um estado terminal (`concluida` ou `falhou`) **uma única vez**: depois dele, o executor volta a
`ocioso` e aceita outra tarefa. As tarefas leves do replay não passam por aqui: o worker as executa direto no laço
principal (`src/tasks/worker.py`).
"""

from collections.abc import Mapping
from dataclasses import dataclass
import logging
from typing import Literal, Protocol, runtime_checkable

from src.domain.tarefas import AnalyticalTask
from src.tasks.handlers import ErroDefinitivo, Handler, RecursosTarefas, ResultadoTarefa


SituacaoExecucao = Literal["ocioso", "executando", "concluida", "falhou"]
LIMITE_ERRO = 500
"""Tamanho máximo do `erro_resumido` gravado (diagnóstico curto, sem segredos; contrato §5.4)."""

log = logging.getLogger("aquagraph.worker")


def resumo_erro(erro: BaseException) -> str:
    """`Tipo: mensagem`, numa linha, com no máximo `LIMITE_ERRO` caracteres."""
    texto = " ".join(f"{type(erro).__name__}: {erro}".split()) or type(erro).__name__
    return texto if len(texto) <= LIMITE_ERRO else texto[:LIMITE_ERRO - 1] + "…"


@dataclass(frozen=True, kw_only=True)
class EstadoExecucao:
    """Situação do executor: `ocioso`; `executando` (`tarefa_id`); `concluida` (`resultado`); `falhou` (`erro`,
    `definitivo`: True quando nova tentativa não resolve)."""

    situacao: SituacaoExecucao
    tarefa_id: str | None = None
    resultado: ResultadoTarefa | None = None
    erro: str | None = None
    definitivo: bool = False

    def __post_init__(self) -> None:
        if (self.situacao == "ocioso") != (self.tarefa_id is None):
            raise ValueError("tarefa_id existe exatamente fora de ocioso")
        if (self.situacao == "concluida") != (self.resultado is not None):
            raise ValueError("resultado existe exatamente em concluida")
        if (self.situacao == "falhou") != (self.erro is not None):
            raise ValueError("erro existe exatamente em falhou")


OCIOSO = EstadoExecucao(situacao="ocioso")


@runtime_checkable
class Executor(Protocol):
    def iniciar(self, tarefa: AnalyticalTask) -> None:
        """Começa a executar a tarefa (já reivindicada pelo worker). Executor ocupado -> RuntimeError."""
        ...

    def consultar(self) -> EstadoExecucao:
        """Situação atual; um estado terminal é entregue uma vez e o executor volta a `ocioso`."""
        ...

    def interromper(self) -> None:
        """Abandona a tarefa em curso (ex.: o worker perdeu a posse dela); o executor volta a `ocioso`."""
        ...


def executar_handler(handlers: Mapping[str, Handler], recursos: RecursosTarefas,
                     tarefa: AnalyticalTask) -> EstadoExecucao:
    """Executa o handler do tipo e devolve o estado terminal (`concluida` ou `falhou`), sem levantar exceção.

    Sem handler para o tipo, ou `ErroDefinitivo`: falha definitiva. Qualquer outra exceção: falha temporária.
    """
    handler = handlers.get(tarefa.tipo)
    if handler is None:
        return EstadoExecucao(situacao="falhou", tarefa_id=tarefa.id, definitivo=True,
                              erro=f"sem handler para o tipo {tarefa.tipo}")
    try:
        resultado = handler(recursos, tarefa)
    except ErroDefinitivo as erro:
        return EstadoExecucao(situacao="falhou", tarefa_id=tarefa.id, erro=resumo_erro(erro), definitivo=True)
    except Exception as erro:                                   # temporária: nova tentativa com backoff
        log.warning("handler falhou", exc_info=True, extra={
            "evento": "tarefa.handler_falhou", "tarefa_id": tarefa.id, "tipo": tarefa.tipo})
        return EstadoExecucao(situacao="falhou", tarefa_id=tarefa.id, erro=resumo_erro(erro))
    if not isinstance(resultado, ResultadoTarefa):
        return EstadoExecucao(situacao="falhou", tarefa_id=tarefa.id, definitivo=True,
                              erro=f"handler de {tarefa.tipo} devolveu {type(resultado).__name__}, "
                                   "não ResultadoTarefa")
    return EstadoExecucao(situacao="concluida", tarefa_id=tarefa.id, resultado=resultado)


class InlineExecutor:
    """Executor no mesmo processo (testes; cap. 2 §2.6.7): `iniciar` executa o handler até o fim."""

    def __init__(self, recursos: RecursosTarefas, handlers: Mapping[str, Handler]) -> None:
        if not isinstance(recursos, RecursosTarefas):
            raise TypeError("recursos deve ser RecursosTarefas (src/tasks/handlers.py)")
        self._recursos = recursos
        self._handlers = handlers
        self._estado = OCIOSO

    def iniciar(self, tarefa: AnalyticalTask) -> None:
        if self._estado.situacao != "ocioso":
            raise RuntimeError(f"executor ocupado com a tarefa {self._estado.tarefa_id}")
        self._estado = EstadoExecucao(situacao="executando", tarefa_id=tarefa.id)
        self._estado = executar_handler(self._handlers, self._recursos, tarefa)

    def consultar(self) -> EstadoExecucao:
        estado = self._estado
        if estado.situacao in ("concluida", "falhou"):
            self._estado = OCIOSO                               # entregue uma vez
        return estado

    def interromper(self) -> None:
        self._estado = OCIOSO
