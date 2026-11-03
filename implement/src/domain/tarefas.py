"""TOP-01 (cap. 2 §2.2.3, §2.5.1 e §2.5.6; `contracts/README.md` §5.4 e §5.5, v2 aplicada; DEC-032, grupos m e n;
DEC-033; DEC-041; DEC-042; DEC-044): tarefas persistentes e metadados de artefato.

Camada 3 (domínio): só biblioteca padrão. As dataclasses espelham, campo a campo, as tabelas do contrato
(`AnalyticalTask` = §5.4; `AnalysisArtifact` = §5.5), conferidas pelo `test_contrato_modelos` (DEC-032, item 3):
obrigatório no contrato = sem default; opcional = default `None`; enum = `Literal`.

- `AnalyticalTask`: uma tarefa da fila (`analytical_tasks`). Tipos v2 (grupo m): + `liberacao_replay` e
  `controle_replay` (tick e comandos do replay; DEC-041, DEC-042) e `avaliacao_hipoteses` (DEC-044).
  Máquina de estados (`TRANSICOES`): `pendente` -> `executando` (reivindicação) -> `concluida` | `falhou` |
  `aguardando_nova_tentativa` (erro temporário ou tarefa abandonada) -> `executando` …; `pendente` e
  `aguardando_nova_tentativa` -> `cancelada`. As invariantes de cada estado (`__post_init__`) são as mesmas das
  restrições CHECK da revisão `0002_tarefas_artefatos`.
- `AnalysisArtifact`: metadados de um artefato fora do banco (grupo n): classificação de proveniência
  `real | simulado | sintetico | ilustrativo` (DEC-033, eixo b; `estimado` saiu: é origem de valor).
- `EventoTarefa`: uma linha append-only de `analytical_task_events` (cada mudança de estado).
- `nova_tarefa(...)`: fábrica de uma tarefa nova (`pendente`, 0 tentativas, ID `tarefa-<uuid4>`), usada pelo
  `TaskService` e pelo `ReplayService` (`pedir`, `registrar_liberacoes_devidas`).
- `atraso_nova_tentativa(n)`: backoff de 10 s × 2ⁿ⁻¹ (cap. 2 §2.5.6; proposto, não validado), usado pelo worker
  (TOP-06) ao falhar com erro temporário.
- Exceções: `TarefaJaRegistrada` (ID repetido), `TarefaInexistente`, `TransicaoTarefaInvalida` (estado ou executor
  errado), `ArtefatoJaRegistrado` (append-only).

Garantia de entrega: **pelo menos uma vez**, não exatamente uma vez (contrato §5.4): os efeitos são idempotentes
(chave de idempotência única; efeitos chaveados pela tarefa ou pelo índice da amostra).
"""

from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
import json
import math
import re
from typing import Literal, get_args
import uuid


TipoTarefa = Literal[
    "ingestao", "deteccao", "localizacao", "priorizacao", "simulacao", "treinamento", "backup",
    "liberacao_replay", "controle_replay", "avaliacao_hipoteses",
]
OrigemTarefa = Literal["agendador", "interface", "assistente"]
EstadoTarefa = Literal["pendente", "executando", "concluida", "falhou", "aguardando_nova_tentativa", "cancelada"]
ClasseProveniencia = Literal["real", "simulado", "sintetico", "ilustrativo"]

TIPOS_TAREFA: tuple[str, ...] = get_args(TipoTarefa)
ORIGENS_TAREFA: tuple[str, ...] = get_args(OrigemTarefa)
ESTADOS_TAREFA: tuple[str, ...] = get_args(EstadoTarefa)
PROVENIENCIAS_ARTEFATO: tuple[str, ...] = get_args(ClasseProveniencia)

TIPOS_LEVES = ("liberacao_replay", "controle_replay")
"""Tarefas leves do replay: reivindicadas com prioridade e executadas no laço principal do worker (cap. 2 §2.5.6)."""

ESTADOS_REIVINDICAVEIS = ("pendente", "aguardando_nova_tentativa")
ESTADOS_TERMINAIS = ("concluida", "falhou", "cancelada")

TRANSICOES: dict[str | None, frozenset[str]] = {
    None: frozenset({"pendente"}),                                   # registro
    "pendente": frozenset({"executando", "cancelada"}),
    "aguardando_nova_tentativa": frozenset({"executando", "cancelada"}),
    "executando": frozenset({"concluida", "falhou", "aguardando_nova_tentativa"}),
    "concluida": frozenset(),
    "falhou": frozenset(),
    "cancelada": frozenset(),
}
"""Máquina de estados da fila. `executando` -> `aguardando_nova_tentativa` cobre o erro temporário e a tarefa
abandonada (sem heartbeat) com tentativas restantes; sem tentativas restantes, o destino é `falhou`."""

PRIORIDADE_PADRAO = 5
PRIORIDADE_REPLAY = 10
"""Maior número = reivindicada antes. As tarefas leves do replay passam à frente das pesadas."""

LIMITE_TENTATIVAS_PADRAO = 3                  # cap. 2 §2.5.6; [tarefas] limite_tentativas das regras
BACKOFF_BASE_S = 10                           # 10 s × 2ⁿ⁻¹ (proposto, não validado)
PREFIXO_TAREFA = "tarefa-"
SHA256 = re.compile(r"[0-9a-f]{64}")
CHAVES_SECRETAS = re.compile(r"senha|password|passwd|secret|segredo|token|api_?key|credencia", re.IGNORECASE)
"""Nomes de parâmetro recusados: `parametros` é gravado no banco e nunca leva segredo (contrato §5.4)."""


class TarefaJaRegistrada(ValueError):
    """Outra tarefa já usa este ID (com outra chave de idempotência); nada foi gravado."""


class TarefaInexistente(LookupError):
    """Não há tarefa com este ID."""


class TransicaoTarefaInvalida(ValueError):
    """Operação incompatível com o estado da tarefa ou com o executor que a reivindicou; nada foi gravado."""


class ArtefatoJaRegistrado(ValueError):
    """Artefato com o mesmo ID ou o mesmo (sha256, localizacao) já registrado (append-only); nada foi gravado."""


def _texto(valor: object, nome: str) -> None:
    if not isinstance(valor, str) or not valor.strip() or "\x00" in valor:
        raise ValueError(f"{nome} deve ser texto não vazio, sem NUL")


def _texto_opcional(valor: object, nome: str) -> None:
    if valor is not None:
        _texto(valor, nome)


def _instante(valor: object, nome: str, *, obrigatorio: bool = False) -> None:
    if valor is None:
        if obrigatorio:
            raise ValueError(f"{nome} é obrigatório")
        return
    if not isinstance(valor, datetime) or valor.utcoffset() is None:
        raise ValueError(f"{nome} deve ser datetime com timezone")


def _inteiro(valor: object, nome: str, minimo: int | None = None) -> None:
    if type(valor) is not int:
        raise ValueError(f"{nome} deve ser inteiro")
    if minimo is not None and valor < minimo:
        raise ValueError(f"{nome} deve ser >= {minimo}")


def conferir_parametros(parametros: object) -> None:
    """`parametros`: objeto JSON (dict com chaves texto), sem NaN/infinito e sem nome de segredo em nenhum nível."""
    if not isinstance(parametros, dict):
        raise ValueError("parametros deve ser um objeto (dict)")

    def visitar(valor: object, caminho: str) -> None:
        if isinstance(valor, dict):
            for chave, item in valor.items():
                if not isinstance(chave, str):
                    raise ValueError(f"parametros{caminho}: chave não textual {chave!r}")
                if CHAVES_SECRETAS.search(chave):
                    raise ValueError(f"parametros{caminho}: '{chave}' parece segredo; tarefas não guardam segredos")
                visitar(item, f"{caminho}.{chave}")
        elif isinstance(valor, (list, tuple)):
            for indice, item in enumerate(valor):
                visitar(item, f"{caminho}[{indice}]")
        elif isinstance(valor, float) and not math.isfinite(valor):
            raise ValueError(f"parametros{caminho}: número não finito")
        elif isinstance(valor, str) and "\x00" in valor:
            raise ValueError(f"parametros{caminho}: texto com NUL")
        elif valor is not None and not isinstance(valor, (str, int, float, bool)):
            raise ValueError(f"parametros{caminho}: valor não serializável em JSON ({type(valor).__name__})")

    visitar(parametros, "")
    json.dumps(parametros, allow_nan=False)


@dataclass(frozen=True, kw_only=True)
class AnalyticalTask:
    """Tarefa persistente (`contracts/README.md` §5.4, v2). Valor imutável; `parametros` é copiado pelos repositórios."""

    id: str
    tipo: TipoTarefa
    origem: OrigemTarefa
    parametros: dict
    prioridade: int
    chave_idempotencia: str
    estado: EstadoTarefa
    criada_em: datetime
    tentativas: int
    limite_tentativas: int
    janela_id: str | None = None
    iniciada_em: datetime | None = None
    concluida_em: datetime | None = None
    proxima_tentativa_em: datetime | None = None
    executor_id: str | None = None
    heartbeat_em: datetime | None = None
    rede_versao: str | None = None
    modelo_versao: str | None = None
    resultado_ref: str | None = None
    artefato_ref: str | None = None
    erro_resumido: str | None = None
    log_ref: str | None = None

    def __post_init__(self) -> None:
        _texto(self.id, "id")
        if self.tipo not in TIPOS_TAREFA:
            raise ValueError(f"tipo {self.tipo!r} fora de {TIPOS_TAREFA}")
        if self.origem not in ORIGENS_TAREFA:
            raise ValueError(f"origem {self.origem!r} fora de {ORIGENS_TAREFA}")
        if self.estado not in ESTADOS_TAREFA:
            raise ValueError(f"estado {self.estado!r} fora de {ESTADOS_TAREFA}")
        conferir_parametros(self.parametros)
        _inteiro(self.prioridade, "prioridade")
        _texto(self.chave_idempotencia, "chave_idempotencia")
        _inteiro(self.tentativas, "tentativas", 0)
        _inteiro(self.limite_tentativas, "limite_tentativas", 1)
        if self.tentativas > self.limite_tentativas:
            raise ValueError("tentativas não pode passar de limite_tentativas")
        _instante(self.criada_em, "criada_em", obrigatorio=True)
        for nome in ("iniciada_em", "concluida_em", "proxima_tentativa_em", "heartbeat_em"):
            _instante(getattr(self, nome), nome)
        for nome in ("janela_id", "executor_id", "rede_versao", "modelo_versao", "resultado_ref", "artefato_ref",
                     "erro_resumido", "log_ref"):
            _texto_opcional(getattr(self, nome), nome)
        # Invariantes por estado (as mesmas restrições CHECK da 0002).
        if self.estado == "pendente" and (self.tentativas, self.iniciada_em, self.concluida_em) != (0, None, None):
            raise ValueError("pendente: 0 tentativas, sem início nem conclusão")
        if self.estado == "executando" and None in (self.executor_id, self.heartbeat_em, self.iniciada_em):
            raise ValueError("executando exige executor_id, heartbeat_em e iniciada_em")
        if self.estado == "executando" and self.tentativas < 1:
            raise ValueError("executando exige ao menos uma tentativa")
        if self.estado == "aguardando_nova_tentativa" and (self.proxima_tentativa_em is None
                                                            or self.erro_resumido is None):
            raise ValueError("aguardando_nova_tentativa exige proxima_tentativa_em e erro_resumido")
        if (self.estado == "aguardando_nova_tentativa") != (self.proxima_tentativa_em is not None):
            raise ValueError("proxima_tentativa_em só existe em aguardando_nova_tentativa")
        if (self.estado in ESTADOS_TERMINAIS) != (self.concluida_em is not None):
            raise ValueError("concluida_em existe exatamente nos estados terminais")
        if self.estado == "falhou" and self.erro_resumido is None:
            raise ValueError("falhou exige erro_resumido")

    @property
    def leve(self) -> bool:
        """Tarefa leve do replay (laço principal do worker)."""
        return self.tipo in TIPOS_LEVES


@dataclass(frozen=True, kw_only=True)
class AnalysisArtifact:
    """Metadados de artefato (`contracts/README.md` §5.5, v2). O arquivo fica fora do banco (cap. 2 §2.6.1, item 6)."""

    id: str
    localizacao: str
    versao: str
    sha256: str
    criado_em: datetime
    origem: str
    proveniencia: ClasseProveniencia
    execucao_id: str | None = None
    rede_versao: str | None = None
    modelo_versao: str | None = None
    configuracao_versao: str | None = None

    def __post_init__(self) -> None:
        for nome in ("id", "localizacao", "versao", "origem"):
            _texto(getattr(self, nome), nome)
        if not isinstance(self.sha256, str) or not SHA256.fullmatch(self.sha256):
            raise ValueError("sha256 deve ter 64 dígitos hexadecimais minúsculos")
        _instante(self.criado_em, "criado_em", obrigatorio=True)
        if self.proveniencia not in PROVENIENCIAS_ARTEFATO:
            raise ValueError(f"proveniencia {self.proveniencia!r} fora de {PROVENIENCIAS_ARTEFATO} (DEC-033)")
        for nome in ("execucao_id", "rede_versao", "modelo_versao", "configuracao_versao"):
            _texto_opcional(getattr(self, nome), nome)


@dataclass(frozen=True, kw_only=True)
class EventoTarefa:
    """Uma linha append-only de `analytical_task_events`: mudança de estado de uma tarefa."""

    tarefa_id: str
    seq: int                                 # 1, 2, 3… por tarefa, sem lacunas
    de: str | None                           # None no registro
    para: str
    em: datetime
    executor_id: str | None
    detalhe: str | None = field(default=None)


def nova_tarefa_id() -> str:
    """ID de tarefa novo (`tarefa-<uuid4 hex>`)."""
    return f"{PREFIXO_TAREFA}{uuid.uuid4().hex}"


def nova_tarefa(tipo: str, origem: str, parametros: dict, *, chave_idempotencia: str, agora: datetime,
                prioridade: int = PRIORIDADE_PADRAO, janela_id: str | None = None, rede_versao: str | None = None,
                modelo_versao: str | None = None, limite_tentativas: int = LIMITE_TENTATIVAS_PADRAO) -> AnalyticalTask:
    """Tarefa nova, em `pendente`, com 0 tentativas e ID novo; os demais campos ficam vazios."""
    return AnalyticalTask(
        id=nova_tarefa_id(), tipo=tipo, origem=origem, parametros=parametros, prioridade=prioridade,
        chave_idempotencia=chave_idempotencia, estado="pendente", criada_em=agora, tentativas=0,
        limite_tentativas=limite_tentativas, janela_id=janela_id, rede_versao=rede_versao,
        modelo_versao=modelo_versao)


def conferir_nova(tarefa: AnalyticalTask) -> None:
    """O que `TaskRepository.enqueue` exige: uma tarefa recém-criada (`pendente`, 0 tentativas, sem execução)."""
    if not isinstance(tarefa, AnalyticalTask):
        raise TypeError("enqueue recebe uma AnalyticalTask (src/domain/tarefas.py)")
    if tarefa.estado != "pendente" or any(getattr(tarefa, nome) is not None for nome in (
            "executor_id", "heartbeat_em", "resultado_ref", "artefato_ref", "erro_resumido", "log_ref")):
        raise ValueError("enqueue registra só tarefa nova: pendente, 0 tentativas e sem execução")


def atraso_nova_tentativa(tentativas: int) -> timedelta:
    """Backoff da n-ésima tentativa que falhou: 10 s, 20 s, 40 s… (10 s × 2ⁿ⁻¹; cap. 2 §2.5.6)."""
    _inteiro(tentativas, "tentativas", 1)
    return timedelta(seconds=BACKOFF_BASE_S * 2 ** (tentativas - 1))


# --------------------------------------------------------------------------------------------------
# Transições puras da fila. Cada implementação de `TaskRepository` bloqueia a tarefa (trava na memória;
# `SELECT … FOR UPDATE [SKIP LOCKED]` no PostgreSQL), aplica uma destas funções e grava o resultado e o evento
# na mesma transação — a mesma regra nas duas implementações. Violação -> `TransicaoTarefaInvalida`, sem efeito.


def exigir_agora(agora: object) -> datetime:
    if not isinstance(agora, datetime) or agora.utcoffset() is None:
        raise ValueError("agora deve ser datetime com timezone")
    return agora


def exigir_prazo(prazo: object) -> timedelta:
    if not isinstance(prazo, timedelta) or prazo <= timedelta(0):
        raise ValueError("prazo deve ser timedelta positivo")
    return prazo


def exigir_limite(limite: object) -> int:
    if type(limite) is not int or limite < 1:
        raise ValueError("limite deve ser inteiro positivo")
    return limite


def _exigir_dono(tarefa: AnalyticalTask, executor_id: str) -> None:
    if tarefa.estado != "executando":
        raise TransicaoTarefaInvalida(f"tarefa {tarefa.id} em {tarefa.estado}, não em executando")
    if tarefa.executor_id != executor_id:
        raise TransicaoTarefaInvalida(f"tarefa {tarefa.id} reivindicada por outro executor")


def reivindicavel(tarefa: AnalyticalTask, agora: datetime) -> bool:
    """`pendente`, ou `aguardando_nova_tentativa` com o backoff vencido (`proxima_tentativa_em <= agora`)."""
    return tarefa.estado == "pendente" or (
        tarefa.estado == "aguardando_nova_tentativa" and tarefa.proxima_tentativa_em <= agora)


def ordem_da_fila(tarefa: AnalyticalTask) -> tuple:
    """Chave de ordenação da reivindicação: maior prioridade, depois a mais antiga, depois o ID."""
    return (-tarefa.prioridade, tarefa.criada_em, tarefa.id)


def reivindicar(tarefa: AnalyticalTask, executor_id: str, agora: datetime) -> AnalyticalTask:
    """-> `executando`: executor, heartbeat e início = agora; uma tentativa a mais; backoff limpo."""
    _texto(executor_id, "executor_id")
    exigir_agora(agora)
    if not reivindicavel(tarefa, agora):
        raise TransicaoTarefaInvalida(f"tarefa {tarefa.id} em {tarefa.estado} não é reivindicável agora")
    if tarefa.tentativas >= tarefa.limite_tentativas:
        raise TransicaoTarefaInvalida(f"tarefa {tarefa.id} sem tentativas restantes")
    return replace(tarefa, estado="executando", executor_id=executor_id, heartbeat_em=agora, iniciada_em=agora,
                   tentativas=tarefa.tentativas + 1, proxima_tentativa_em=None)


def concluir(tarefa: AnalyticalTask, executor_id: str, agora: datetime, *, resultado_ref: str | None,
             artefato_ref: str | None) -> AnalyticalTask:
    """`executando` (pelo mesmo executor) -> `concluida`, com as referências do resultado."""
    exigir_agora(agora)
    _exigir_dono(tarefa, executor_id)
    return replace(tarefa, estado="concluida", concluida_em=agora, resultado_ref=resultado_ref,
                   artefato_ref=artefato_ref)


def falhar(tarefa: AnalyticalTask, executor_id: str, agora: datetime, *, erro_resumido: str, log_ref: str | None,
           nova_tentativa_em: datetime | None) -> AnalyticalTask:
    """`executando` -> `aguardando_nova_tentativa` (erro temporário com tentativas restantes) ou `falhou`.

    `nova_tentativa_em=None` (erro definitivo) ou tentativas esgotadas -> `falhou`.
    """
    exigir_agora(agora)
    _exigir_dono(tarefa, executor_id)
    _texto(erro_resumido, "erro_resumido")
    if nova_tentativa_em is not None:
        exigir_agora(nova_tentativa_em)
        if tarefa.tentativas < tarefa.limite_tentativas:
            return replace(tarefa, estado="aguardando_nova_tentativa", proxima_tentativa_em=nova_tentativa_em,
                           erro_resumido=erro_resumido, log_ref=log_ref)
    return replace(tarefa, estado="falhou", concluida_em=agora, erro_resumido=erro_resumido, log_ref=log_ref)


def abandonada(tarefa: AnalyticalTask, agora: datetime, prazo: timedelta) -> bool:
    """`executando` sem heartbeat há `prazo` ou mais (cap. 2 §2.5.6: 30 s)."""
    return tarefa.estado == "executando" and agora - tarefa.heartbeat_em >= prazo


def recuperar(tarefa: AnalyticalTask, agora: datetime, prazo: timedelta) -> AnalyticalTask:
    """Tarefa abandonada -> `aguardando_nova_tentativa` imediata (`proxima_tentativa_em = agora`) ou, sem tentativas
    restantes, `falhou`. O executor e o último heartbeat ficam registrados para auditoria (CA-041)."""
    exigir_agora(agora)
    exigir_prazo(prazo)
    if not abandonada(tarefa, agora, prazo):
        raise TransicaoTarefaInvalida(f"tarefa {tarefa.id} não está abandonada")
    erro = (f"abandonada: sem heartbeat do executor {tarefa.executor_id} desde {tarefa.heartbeat_em.isoformat()} "
            f"(prazo {prazo.total_seconds():g} s)")
    if tarefa.tentativas < tarefa.limite_tentativas:
        return replace(tarefa, estado="aguardando_nova_tentativa", proxima_tentativa_em=agora, erro_resumido=erro)
    return replace(tarefa, estado="falhou", concluida_em=agora, erro_resumido=erro)


def cancelar(tarefa: AnalyticalTask, agora: datetime, motivo: str) -> AnalyticalTask:
    """`pendente`/`aguardando_nova_tentativa` -> `cancelada`. Tarefa em execução ou terminal: recusa."""
    exigir_agora(agora)
    _texto(motivo, "motivo")
    if tarefa.estado not in ESTADOS_REIVINDICAVEIS:
        raise TransicaoTarefaInvalida(f"tarefa {tarefa.id} em {tarefa.estado} não pode ser cancelada")
    return replace(tarefa, estado="cancelada", concluida_em=agora, proxima_tentativa_em=None,
                   erro_resumido=f"cancelada: {motivo}")


def detalhe_do_evento(antes: AnalyticalTask | None, depois: AnalyticalTask) -> str | None:
    """Texto do evento de uma transição (sem segredos: só origem, erro resumido ou referência)."""
    if antes is None:
        return f"registrada (origem {depois.origem})"
    if depois.estado in ("falhou", "aguardando_nova_tentativa", "cancelada"):
        return depois.erro_resumido
    if depois.estado == "concluida":
        return depois.resultado_ref or depois.artefato_ref
    return None
