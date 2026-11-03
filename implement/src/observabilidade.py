"""TOP-15 (cap. 2 §2.7.3 e §2.3.1; DEC-026, item 4; CA-042): logs JSON por processo, sem segredos.

Camada "Configuração e logs" (cap. 2 §2.3.1): só biblioteca padrão e nenhum import interno. Quem chama passa os
valores da configuração (`Configuracao.dir_dados` e `Configuracao.log`).

- `configurar_logs(componente, diretorio_logs=…)`: uma linha JSON por registro (ou texto, `formato="texto"`), em
  stdout e em **um arquivo por processo**, `<diretorio_logs>/<componente>-<pid>.log`, com `RotatingFileHandler`
  (5 MB × 3) — ou `FileHandler` sem rotação (`rotacao=False`, ferramentas: `ferramenta-<nome>-<pid>.log`). Ao
  iniciar, apaga os arquivos **do seu componente** com mais de 7 dias (`limpar_logs_antigos`; os de outro
  componente, como `worker-filho-*` para o `worker`, não são tocados). Nenhum arquivo é compartilhado entre
  processos: no Windows a rotação de um arquivo aberto por outro processo falha com `PermissionError` ("Logging
  error"; experimento `critica_viab/rot.py` do cap. 2 §2.7.3). O filho do executor usa o componente
  `worker-filho` (`worker-filho-<pid>.log`).
- Campos de cada linha: `ts` (UTC, `…Z`), `nivel`, `componente`, `pid`, `evento`, `tarefa_id`, `replay_id`,
  `cenario_id`, `duracao_ms`, `mensagem` (os ausentes ficam de fora) e os demais `extra` do registro (ex.:
  `liberadas`, `cursor`, `tipo`, `erro`), mais `excecao` quando há traceback.
- **Sem segredos** (DEC-026, item 4): `remover_segredos` tira a senha de DSN em URL (`esquema://usuario:senha@` ->
  `esquema://usuario:***@`), de DSN em palavras-chave (`password=…`), de variáveis (`PGPASSWORD=…`) e de linhas no
  formato do pgpass (`host:porta:banco:usuario:senha`); `sanitizar` mascara, em qualquer profundidade de dicionário
  (ex.: `parametros` de uma tarefa), os valores de chaves sensíveis (`senha`, `password`, `token`, `segredo`,
  `secret`, `credencial`, `api_key`, `pgpass`…) e aplica `remover_segredos` a todo texto. Mensagem, `extra` e
  traceback passam pelos dois antes de serem gravados.
- `EVENTOS_OBRIGATORIOS`: os eventos do cap. 2 §2.7.3 e o módulo que emite cada um (ou a tarefa que o cria, para os
  que dependem de fatias futuras).
- `COMPONENTE_WORKER`/`COMPONENTE_AGENDADOR`: nomes dos componentes nos logs e em `process_heartbeats`.
"""

from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
import json
import logging
import logging.handlers
import os
from pathlib import Path
import re
import sys
import time
from typing import Any


COMPONENTE_WORKER = "worker"
COMPONENTE_AGENDADOR = "agendador"
COMPONENTE_FILHO = "worker-filho"

TAMANHO_MAXIMO_BYTES = 5 * 1024 * 1024          # cap. 2 §2.7.3: 5 MB × 3
ARQUIVOS_DE_RESERVA = 3
DIAS_DE_RETENCAO = 7
MASCARA = "***"

CAMPOS = ("ts", "nivel", "componente", "pid", "evento", "tarefa_id", "replay_id", "cenario_id", "duracao_ms",
          "mensagem")
"""Ordem dos campos fixos de cada linha (cap. 2 §2.7.3; `pid` identifica o processo dono do arquivo)."""

EVENTOS_OBRIGATORIOS: Mapping[str, str] = {
    "replay.pedido": "src/services/replay_service.py (pedir)",
    "replay.tick": "src/services/replay_service.py (liberar)",
    "replay.falhou": "src/services/replay_service.py (falhar)",
    "tarefa.enfileirada": "src/services/replay_service.py (registrar_liberacoes_devidas), src/services/task_service.py",
    "tarefa.iniciada": "src/tasks/worker.py (tarefa pesada)",
    "tarefa.concluida": "src/tasks/worker.py",
    "tarefa.falhou": "src/tasks/worker.py",
    "tarefa.abandonada": "src/tasks/scheduler.py (reconciliar_tarefas)",
    "executor.filho_reiniciado": "src/tasks/executor.py (SubprocessExecutor)",
    "importacao.lote": "pendente: TOP-08.c (DataIntegrationService, lote de importação)",
    "agendador.rotina": "src/tasks/scheduler.py (executar_rotina)",
    "assistente.indisponivel": "pendente: F09 (M16; assistente opcional, DEC-050)",
}
"""Eventos obrigatórios do cap. 2 §2.7.3 -> quem os emite. "pendente: …" = o produtor nasce na tarefa citada."""

_COMPONENTE = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
_ATRIBUTOS_PADRAO = frozenset(vars(logging.LogRecord("", 0, "", 0, "", None, None))) | {"message", "asctime",
                                                                                         "taskName"}
_CHAVE_SENSIVEL = re.compile(
    r"(senha|password|passwd|pwd|token|segredo|secret|credenc|credential|api[_-]?key|chave[_-]?api|pgpass"
    r"|private[_-]?key|authorization)", re.IGNORECASE)
_SEGREDOS_EM_TEXTO = (
    # DSN em URL: esquema://usuario:senha@host -> esquema://usuario:***@host
    (re.compile(r"(?P<pre>\b[a-zA-Z][a-zA-Z0-9+.\-]*://[^\s:/@]+:)(?P<segredo>[^\s@]+)(?=@)"), MASCARA),
    # DSN em palavras-chave e variáveis: password=…, PGPASSWORD=…, senha: …, "token": "…"
    (re.compile(r"(?P<pre>\b(?:[A-Za-z_]*(?:password|passwd|pwd|senha|token|secret|segredo)[A-Za-z_]*)"
                r"[\"']?\s*[=:]\s*[\"']?)(?P<segredo>[^\s\"',;}]+)", re.IGNORECASE), MASCARA),
    # linha do pgpass: host:porta:banco:usuario:senha
    (re.compile(r"(?P<pre>(?:^|(?<=\s))[\w.\-*]+:(?:\d+|\*):[\w\-*]+:[\w\-*]+:)(?P<segredo>\S+)", re.MULTILINE),
     MASCARA),
)


# -- remoção de segredos ---------------------------------------------------------------------------


def remover_segredos(texto: str) -> str:
    """O texto com senhas de DSN, variáveis de senha e linhas do pgpass trocadas por `***` (DEC-026, item 4)."""
    if not isinstance(texto, str):
        raise TypeError("remover_segredos recebe texto")
    for padrao, mascara in _SEGREDOS_EM_TEXTO:
        texto = padrao.sub(lambda achado: achado.group("pre") + mascara, texto)
    return texto


def chave_sensivel(chave: object) -> bool:
    """Se o nome do campo indica segredo (`senha`, `password`, `token`, `api_key`, `pgpass`…)."""
    return isinstance(chave, str) and _CHAVE_SENSIVEL.search(chave) is not None


def sanitizar(valor: Any, *, _profundidade: int = 0) -> Any:
    """Cópia serializável em JSON de `valor`, sem segredos: chaves sensíveis mascaradas em qualquer profundidade e
    `remover_segredos` em todo texto (ex.: `parametros` de uma tarefa, `extra` de um registro)."""
    if _profundidade > 20:
        return MASCARA
    if valor is None or isinstance(valor, (bool, int, float)):
        return valor
    if isinstance(valor, str):
        return remover_segredos(valor)
    if isinstance(valor, datetime):
        return valor.isoformat()
    if isinstance(valor, timedelta):
        return valor.total_seconds()
    if isinstance(valor, Mapping):
        return {str(chave): (MASCARA if chave_sensivel(chave) and conteudo is not None
                             else sanitizar(conteudo, _profundidade=_profundidade + 1))
                for chave, conteudo in valor.items()}
    if isinstance(valor, (list, tuple, set, frozenset)):
        itens = sorted(valor, key=repr) if isinstance(valor, (set, frozenset)) else valor
        return [sanitizar(item, _profundidade=_profundidade + 1) for item in itens]
    return remover_segredos(str(valor))


# -- formatos --------------------------------------------------------------------------------------


def _instante(registro: logging.LogRecord) -> str:
    instante = datetime.fromtimestamp(registro.created, timezone.utc).isoformat(timespec="milliseconds")
    return instante.replace("+00:00", "Z")


def _extras(registro: logging.LogRecord) -> dict[str, Any]:
    return {nome: valor for nome, valor in vars(registro).items()
            if nome not in _ATRIBUTOS_PADRAO and not nome.startswith("_")}


class FormatoJson(logging.Formatter):
    """Uma linha JSON por registro com os campos do cap. 2 §2.7.3, sem segredos."""

    def __init__(self, componente: str) -> None:
        super().__init__()
        self.componente = conferir_componente(componente)

    def linha(self, registro: logging.LogRecord) -> dict[str, Any]:
        extras = _extras(registro)
        linha: dict[str, Any] = {"ts": _instante(registro), "nivel": registro.levelname,
                                 "componente": self.componente, "pid": registro.process}
        for campo in CAMPOS[4:-1]:
            if extras.get(campo) is not None:
                linha[campo] = sanitizar(extras.pop(campo))
        linha["mensagem"] = remover_segredos(registro.getMessage())
        for nome, valor in extras.items():
            chave = f"{nome}_extra" if nome in linha else nome      # não sobrescreve um campo fixo
            linha[chave] = MASCARA if chave_sensivel(nome) and valor is not None else sanitizar(valor)
        if registro.exc_info:
            linha["excecao"] = remover_segredos(self.formatException(registro.exc_info))
        return linha

    def format(self, registro: logging.LogRecord) -> str:
        return json.dumps(self.linha(registro), ensure_ascii=False, default=str)


class FormatoTexto(FormatoJson):
    """`AQUAGRAPH_LOG_FORMATO=texto`: `ts nivel componente[pid] evento: mensagem {extras}`, sem segredos."""

    def format(self, registro: logging.LogRecord) -> str:
        linha = self.linha(registro)
        fixos = (linha.pop("ts"), linha.pop("nivel"), linha.pop("componente"), linha.pop("pid"),
                 linha.pop("evento", "-"), linha.pop("mensagem"))
        excecao = linha.pop("excecao", None)
        texto = "{} {} {}[{}] {}: {}".format(*fixos)
        if linha:
            texto += " " + json.dumps(linha, ensure_ascii=False, default=str)
        return texto if excecao is None else f"{texto}\n{excecao}"


# -- arquivos por processo -------------------------------------------------------------------------


def conferir_componente(componente: object) -> str:
    """`app`, `worker`, `agendador`, `worker-filho`, `ferramenta-<nome>`…: minúsculas, dígitos e hífens."""
    if not isinstance(componente, str) or not _COMPONENTE.fullmatch(componente):
        raise ValueError(f"componente inválido: {componente!r} (esperado [a-z][a-z0-9]* com partes separadas por '-')")
    return componente


def arquivo_de_log(diretorio_logs: Path | str, componente: str, pid: int | None = None) -> Path:
    """`<diretorio_logs>/<componente>-<pid>.log` (cap. 2 §2.7.3: um arquivo por processo)."""
    return Path(diretorio_logs) / f"{conferir_componente(componente)}-{os.getpid() if pid is None else pid}.log"


def limpar_logs_antigos(diretorio_logs: Path | str, componente: str, *, dias: float = DIAS_DE_RETENCAO,
                        agora: float | None = None) -> list[Path]:
    """Apaga os arquivos `<componente>-<pid>.log[.n]` modificados há mais de `dias`; devolve os apagados.

    Só os do próprio componente: `worker-<pid>.log` não casa com `worker-filho-<pid>.log`. Um arquivo que não pode
    ser apagado (ex.: aberto por outro processo no Windows) fica para a próxima partida.
    """
    padrao = re.compile(rf"{re.escape(conferir_componente(componente))}-\d+\.log(?:\.\d+)?")
    limite = (time.time() if agora is None else agora) - dias * 86400
    diretorio = Path(diretorio_logs)
    apagados: list[Path] = []
    if not diretorio.is_dir():
        return apagados
    for arquivo in sorted(diretorio.iterdir()):
        try:
            if padrao.fullmatch(arquivo.name) and arquivo.is_file() and arquivo.stat().st_mtime < limite:
                arquivo.unlink()
                apagados.append(arquivo)
        except OSError:
            continue
    return apagados


def desligar_logs(nome_logger: str = "") -> None:
    """Remove e fecha os manipuladores instalados por `configurar_logs` no logger (o arquivo fica liberado)."""
    logger = logging.getLogger(nome_logger)
    for manipulador in list(logger.handlers):
        if getattr(manipulador, "_aquagraph", False):
            logger.removeHandler(manipulador)
            manipulador.close()


def configurar_logs(componente: str, *, diretorio_logs: Path | str, nivel: str = "INFO", formato: str = "json",
                    stdout: bool = True, rotacao: bool = True, max_bytes: int = TAMANHO_MAXIMO_BYTES,
                    reservas: int = ARQUIVOS_DE_RESERVA, nome_logger: str = "") -> Path:
    """Configura os logs do processo e devolve o caminho do arquivo dele (cap. 2 §2.7.3).

    `nome_logger=""` (o logger raiz, padrão) recebe os registros de todo o processo (`aquagraph.*` e bibliotecas).
    Chamar de novo troca a configuração anterior (os manipuladores dela são fechados).
    """
    componente = conferir_componente(componente)
    if formato not in ("json", "texto"):
        raise ValueError(f"formato de log inválido: {formato!r} (json | texto)")
    if not isinstance(nivel, str) or logging.getLevelName(nivel.upper()) not in range(0, 51):
        raise ValueError(f"nível de log inválido: {nivel!r}")
    if type(max_bytes) is not int or max_bytes <= 0 or type(reservas) is not int or reservas < 1:
        raise ValueError("max_bytes e reservas devem ser inteiros positivos")
    diretorio = Path(diretorio_logs)
    diretorio.mkdir(parents=True, exist_ok=True)
    limpar_logs_antigos(diretorio, componente)
    arquivo = arquivo_de_log(diretorio, componente)
    classe_formato = FormatoJson if formato == "json" else FormatoTexto

    desligar_logs(nome_logger)
    if rotacao:
        no_arquivo: logging.Handler = logging.handlers.RotatingFileHandler(
            arquivo, maxBytes=max_bytes, backupCount=reservas, encoding="utf-8")
    else:
        no_arquivo = logging.FileHandler(arquivo, encoding="utf-8")
    manipuladores = [no_arquivo] + ([logging.StreamHandler(sys.stdout)] if stdout else [])
    logger = logging.getLogger(nome_logger)
    for manipulador in manipuladores:
        manipulador.setFormatter(classe_formato(componente))
        manipulador._aquagraph = True                      # marca: desligar_logs remove só os daqui
        logger.addHandler(manipulador)
    logger.setLevel(nivel.upper())
    if nome_logger:
        logger.propagate = False
    return arquivo
