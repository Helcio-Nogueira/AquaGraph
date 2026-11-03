"""TOP-06.a e TOP-06.b (cap. 2 §2.5.6, §2.6.7, §2.7.3 e §2.9, R1): executores da tarefa **pesada** do worker.

- `Executor` (protocolo): `iniciar(tarefa)`, `consultar() -> EstadoExecucao` e `interromper()`. O worker inicia no
  máximo uma tarefa pesada por vez e a acompanha a cada ciclo (heartbeat, limite de execução, conclusão ou falha).
- `InlineExecutor` (TOP-06.a): executa o handler no **mesmo processo**, de forma síncrona, dentro de `iniciar`
  (testes e perfil `memoria`, cap. 2 §2.6.7). O resultado fica guardado até o próximo `consultar`.
- `SubprocessExecutor` (TOP-06.b): um processo filho `spawn` **reutilizável**, criado já no construtor (aquece os
  imports pesados, como o `wntr`, uma vez só) e mantido entre as tarefas. Pelo `multiprocessing.Pipe` vai **só o
  `tarefa_id`**; o filho monta o próprio contexto pela `fabrica` (padrão `recursos_do_filho`: configuração do
  processo e raiz de composição com o papel `aquagraph_worker`), lê a tarefa pela porta (`repos.tarefas.get`),
  executa o handler (o efeito é persistido pelo handler, no filho) e devolve o `EstadoExecucao` pelo `Pipe`; quem
  grava `complete`/`fail` na fila é o worker, no processo principal. O filho grava log no **próprio arquivo**,
  `<diretorio_logs>/worker-filho-<pid>.log`, nunca no do pai (cap. 2 §2.7.3). `interromper()` (o worker o chama
  quando o limite de execução estoura ou a posse da tarefa se perde) faz `terminate()` — e `kill()` se o filho não
  sair no prazo — e sobe um filho novo; o mesmo acontece quando o filho cai durante uma tarefa (a tarefa falha de
  forma temporária, com nova tentativa). Evento `executor.filho_reiniciado` no log do pai.

`consultar` entrega um estado terminal (`concluida` ou `falhou`) **uma única vez**: depois dele, o executor volta a
`ocioso` e aceita outra tarefa. As tarefas leves do replay não passam por aqui: o worker as executa direto no laço
principal (`src/tasks/worker.py`). O limite de execução (`TaskRepository.limite_execucao_s`) é medido pelo worker,
com o relógio dele, e não pelo executor.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import logging
import multiprocessing
import os
from pathlib import Path
from typing import Literal, Protocol, runtime_checkable

from src.domain.tarefas import AnalyticalTask
from src.tasks.handlers import HANDLERS, ErroDefinitivo, Handler, RecursosTarefas, ResultadoTarefa, montar_recursos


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


# -- SubprocessExecutor (TOP-06.b) -----------------------------------------------------------------

PAPEL_FILHO = "aquagraph_worker"
"""Papel PostgreSQL do processo filho, o mesmo do worker (cap. 2 §2.1 e §2.6.4; DEC-026)."""
PRAZO_ENCERRAMENTO_S = 5.0
"""Espera por um filho que recebeu `terminate()` (ou o pedido de parada) antes do `kill()`."""

FabricaFilho = Callable[[], tuple[RecursosTarefas, Mapping[str, Handler]]]
"""Monta, **dentro do filho**, os recursos e a tabela de handlers. Precisa ser serializável por `pickle` (função de
módulo ou `functools.partial` dela), porque o filho nasce por `spawn`."""


def recursos_do_filho(ambiente: Mapping[str, str] | None = None,
                      arquivo_env: Path | None = None) -> tuple[RecursosTarefas, Mapping[str, Handler]]:
    """Fábrica padrão do filho: configuração do processo (`os.environ` e `implement/.env`) e contexto da raiz de
    composição com o papel `aquagraph_worker` (cap. 2 §2.5.6: "o filho cria seu ContextoAplicacao").

    O filho é outro processo: ele só enxerga as tarefas do pai numa persistência compartilhada (perfil `postgres`).
    No perfil `memoria` a fábrica recusa — ali o executor é o `InlineExecutor` (cap. 2 §2.6.7).
    """
    from src.bootstrap import criar_contexto              # raiz de composição: só nos pontos de entrada (§2.3.1)
    from src.config import carregar_configuracao

    config = carregar_configuracao(ambiente, arquivo_env)
    if config.persistencia != "postgres":
        raise RuntimeError(f"o processo filho exige persistência compartilhada (perfil postgres), não "
                           f"{config.persistencia!r}: no perfil memoria use o InlineExecutor (cap. 2 §2.6.7)")
    return montar_recursos(criar_contexto(config, papel=PAPEL_FILHO)), HANDLERS


def arquivo_log_do_filho(diretorio_logs: Path | str, pid: int) -> Path:
    """`<diretorio_logs>/worker-filho-<pid>.log` (cap. 2 §2.7.3: um arquivo por processo)."""
    return Path(diretorio_logs) / f"worker-filho-{pid}.log"


class _LinhaJson(logging.Formatter):
    """Uma linha JSON por registro, com os campos do cap. 2 §2.7.3 que o filho conhece (até a TOP-15 trazer o
    `configurar_logs` comum)."""

    CAMPOS = ("evento", "tarefa_id", "tipo", "situacao", "erro")

    def format(self, registro: logging.LogRecord) -> str:
        instante = datetime.fromtimestamp(registro.created, timezone.utc).isoformat(timespec="milliseconds")
        linha = {"ts": instante.replace("+00:00", "Z"), "nivel": registro.levelname, "componente": "worker-filho",
                 "pid": registro.process, "mensagem": registro.getMessage()}
        for campo in self.CAMPOS:
            valor = getattr(registro, campo, None)
            if valor is not None:
                linha[campo] = valor
        if registro.exc_info:
            linha["excecao"] = self.formatException(registro.exc_info)
        return json.dumps(linha, ensure_ascii=False, default=str)


def _configurar_log_do_filho(diretorio_logs: str) -> logging.Logger:
    """O logger `aquagraph` do filho grava só no arquivo do filho (nada vai para o arquivo do pai)."""
    diretorio = Path(diretorio_logs)
    diretorio.mkdir(parents=True, exist_ok=True)
    manipulador = logging.FileHandler(arquivo_log_do_filho(diretorio, os.getpid()), encoding="utf-8")
    manipulador.setFormatter(_LinhaJson())
    raiz = logging.getLogger("aquagraph")
    for antigo in list(raiz.handlers):
        raiz.removeHandler(antigo)
    raiz.addHandler(manipulador)
    raiz.setLevel(logging.INFO)
    raiz.propagate = False
    return logging.getLogger("aquagraph.worker.filho")


def _executar_no_filho(recursos: RecursosTarefas, handlers: Mapping[str, Handler], tarefa_id: str,
                       log_filho: logging.Logger) -> EstadoExecucao:
    try:
        tarefa = recursos.contexto.repos.tarefas.get(tarefa_id)
    except Exception as erro:                                   # banco indisponível etc.: temporária
        log_filho.warning("tarefa não lida", exc_info=True, extra={"evento": "tarefa.falhou", "tarefa_id": tarefa_id})
        return EstadoExecucao(situacao="falhou", tarefa_id=tarefa_id,
                              erro=f"tarefa não lida no filho: {resumo_erro(erro)}")
    log_filho.info("tarefa recebida", extra={"evento": "tarefa.iniciada", "tarefa_id": tarefa_id, "tipo": tarefa.tipo})
    estado = executar_handler(handlers, recursos, tarefa)
    log_filho.info("tarefa executada", extra={"evento": "tarefa.executada", "tarefa_id": tarefa_id,
                                              "tipo": tarefa.tipo, "situacao": estado.situacao, "erro": estado.erro})
    return estado


def _principal_do_filho(conexao, fabrica: FabricaFilho, diretorio_logs: str) -> None:
    """Laço do processo filho: recebe `("executar", tarefa_id)` e responde com o `EstadoExecucao`; sai com
    `("parar", None)` ou quando o pai fecha o `Pipe`. Se a fábrica falhar, responde a próxima tarefa com a falha
    (temporária) e sai, para o pai subir outro filho."""
    log_filho = _configurar_log_do_filho(diretorio_logs)
    falha_partida = None
    try:
        recursos, handlers = fabrica()
        log_filho.info("filho pronto", extra={"evento": "executor.filho_pronto"})
    except Exception as erro:
        recursos = handlers = None
        falha_partida = f"contexto do filho indisponível: {resumo_erro(erro)}"
        log_filho.error("fábrica do filho falhou", exc_info=True, extra={"evento": "executor.filho_sem_contexto"})
    while True:
        try:
            comando, tarefa_id = conexao.recv()
        except (EOFError, OSError):                             # o pai fechou o canal ou terminou
            return
        if comando != "executar":
            log_filho.info("filho encerrado", extra={"evento": "executor.filho_encerrado"})
            return
        if falha_partida is not None:
            conexao.send(EstadoExecucao(situacao="falhou", tarefa_id=tarefa_id, erro=falha_partida))
            return
        conexao.send(_executar_no_filho(recursos, handlers, tarefa_id, log_filho))


class SubprocessExecutor:
    """Executor num processo filho `spawn` reutilizável (cap. 2 §2.5.6), com `terminate()`/`kill()` e filho novo.

    `diretorio_logs`: onde o filho cria `worker-filho-<pid>.log` (na operação, `AQUAGRAPH_DIR_DADOS/logs`).
    `fabrica`: `recursos_do_filho` por padrão; os testes injetam outra (serializável por `pickle`).
    Chame `encerrar()` (ou use `with`) ao fim: o filho recebe o pedido de parada e, se não sair, é terminado.
    """

    def __init__(self, *, diretorio_logs: Path | str, fabrica: FabricaFilho = recursos_do_filho,
                 prazo_encerramento_s: float = PRAZO_ENCERRAMENTO_S) -> None:
        if not isinstance(diretorio_logs, (str, Path)) or not str(diretorio_logs).strip():
            raise ValueError("diretorio_logs deve ser um caminho não vazio")
        if not callable(fabrica):
            raise TypeError("fabrica deve ser chamável () -> (RecursosTarefas, handlers)")
        if not isinstance(prazo_encerramento_s, (int, float)) or prazo_encerramento_s <= 0:
            raise ValueError("prazo_encerramento_s deve ser positivo")
        self._diretorio_logs = str(diretorio_logs)
        self._fabrica = fabrica
        self._prazo = float(prazo_encerramento_s)
        self._mp = multiprocessing.get_context("spawn")
        self._processo = None
        self._conexao = None
        self._estado = OCIOSO
        self._encerrado = False
        self.reinicios = 0
        self._subir_filho(None)

    # -- consulta --------------------------------------------------------------------------------

    @property
    def processo(self):
        """O `multiprocessing.Process` do filho atual (leitura; diagnóstico e testes)."""
        return self._processo

    @property
    def pid(self) -> int | None:
        return None if self._processo is None else self._processo.pid

    # -- protocolo Executor ----------------------------------------------------------------------

    def iniciar(self, tarefa: AnalyticalTask) -> None:
        if self._encerrado:
            raise RuntimeError("executor encerrado")
        if self._estado.situacao != "ocioso":
            raise RuntimeError(f"executor ocupado com a tarefa {self._estado.tarefa_id}")
        if not self._processo.is_alive():
            self._trocar_filho(f"filho parado antes da tarefa {tarefa.id} (exitcode {self._processo.exitcode})")
        try:
            self._conexao.send(("executar", tarefa.id))          # só o ID: o filho lê a tarefa pela porta
        except OSError:
            self._trocar_filho(f"canal com o filho fechado antes da tarefa {tarefa.id}")
            self._conexao.send(("executar", tarefa.id))
        self._estado = EstadoExecucao(situacao="executando", tarefa_id=tarefa.id)

    def consultar(self) -> EstadoExecucao:
        estado = self._estado
        if estado.situacao != "executando":
            if estado.situacao in ("concluida", "falhou"):
                self._estado = OCIOSO
            return estado
        resposta = self._receber()
        if resposta is None and not self._processo.is_alive():
            resposta = self._receber()                           # respondeu e saiu entre as duas leituras?
            if resposta is None:
                codigo = self._processo.exitcode
                self._trocar_filho(f"filho terminou durante a tarefa {estado.tarefa_id} (exitcode {codigo})")
                resposta = EstadoExecucao(situacao="falhou", tarefa_id=estado.tarefa_id,
                                          erro=f"processo filho terminou inesperadamente (exitcode {codigo})")
        if resposta is None:
            return estado
        if resposta.tarefa_id != estado.tarefa_id:              # não acontece com um filho por vez; por garantia
            self._trocar_filho(f"resposta para outra tarefa ({resposta.tarefa_id})")
            resposta = EstadoExecucao(situacao="falhou", tarefa_id=estado.tarefa_id,
                                      erro=f"filho respondeu pela tarefa {resposta.tarefa_id}")
        self._estado = OCIOSO                                    # terminal entregue uma vez
        return resposta

    def interromper(self) -> None:
        """Abandona a tarefa em curso: `terminate()` (e `kill()` se preciso) do filho e um filho novo."""
        if self._estado.situacao == "executando" and not self._encerrado:
            self._trocar_filho(f"tarefa {self._estado.tarefa_id} interrompida pelo worker")
        self._estado = OCIOSO

    # -- ciclo de vida ---------------------------------------------------------------------------

    def encerrar(self) -> None:
        """Para o filho (pedido de parada; `terminate()`/`kill()` se não sair no prazo). Definitivo."""
        if self._encerrado:
            return
        self._encerrado = True
        if self._estado.situacao != "executando" and self._processo.is_alive():
            try:
                self._conexao.send(("parar", None))
            except OSError:
                pass
            self._processo.join(self._prazo)
        self._parar_processo()
        self._estado = OCIOSO

    def __enter__(self) -> "SubprocessExecutor":
        return self

    def __exit__(self, *_) -> None:
        self.encerrar()

    # -- auxiliares ------------------------------------------------------------------------------

    def _receber(self) -> EstadoExecucao | None:
        try:
            if not self._conexao.poll():
                return None
            resposta = self._conexao.recv()
        except (EOFError, OSError):                              # filho caiu: tratado pela verificação de vida
            return None
        if not isinstance(resposta, EstadoExecucao) or resposta.situacao not in ("concluida", "falhou"):
            return EstadoExecucao(situacao="falhou", tarefa_id=self._estado.tarefa_id,
                                  erro=f"resposta inesperada do filho: {type(resposta).__name__}")
        return resposta

    def _subir_filho(self, motivo: str | None) -> None:
        pai, filho = self._mp.Pipe(duplex=True)
        processo = self._mp.Process(target=_principal_do_filho, args=(filho, self._fabrica, self._diretorio_logs),
                                    name="aquagraph-worker-filho", daemon=True)
        processo.start()
        filho.close()                                            # só o filho fica com a outra ponta: EOF se ele cair
        self._processo, self._conexao = processo, pai
        if motivo is None:
            log.info("filho iniciado", extra={"evento": "executor.filho_iniciado", "pid": processo.pid})
            return
        self.reinicios += 1
        log.warning("filho reiniciado", extra={"evento": "executor.filho_reiniciado", "pid": processo.pid,
                                               "motivo": motivo})

    def _parar_processo(self) -> None:
        processo = self._processo
        if processo.is_alive():
            processo.terminate()
            processo.join(self._prazo)
        if processo.is_alive():
            processo.kill()
            processo.join(self._prazo)
        self._conexao.close()

    def _trocar_filho(self, motivo: str) -> None:
        self._parar_processo()
        self._subir_filho(motivo)
