"""DF-01 (cap. 2 §2.5.5; cap. 3 §3.3.16-B e §3.7.4; cap. 4 §4.6.2; DEC-036, DEC-042, DEC-054): alertas do setor —
Protocolo `AlertService`, DTO `Alerta` e as regras puras de atualidade, comunicação, severidade e banner.

A UI consome `AlertService` (cap. 4 §4.4.2, linha `alertas`): a aba Detecta, o banner e os anéis do mapa. Nesta fase,
o perfil `demo` (`src/demo/`) o implementa; a implementação real (T02-03) entra neste módulo, com o mesmo Protocolo e
as mesmas regras puras abaixo, e substitui a demo sem reescrever telas (DEC-054, item 4).

- `derive(setor_id, instante_referencia)`: os alertas ativos no instante simulado `instante_referencia`, que não
  passa do "agora" da reprodução (instante da amostra `cursor`; DEC-035, RNF-014). Antes da primeira amostra não há
  "agora": a lista é vazia e quem consulta mostra "Reprodução não iniciada", nunca "Normal" (CA-042). Cada alerta cita
  a regra (`regra_id`) e a versão das regras (`versao_regras`).
- Regras puras (DEC-036, DEC-042; `[atualidade]` e `[severidade]` de `config/regras-v1.toml`), sem E/S: a
  atualidade e o status de comunicação em **tempo simulado**, a severidade de cada tipo, a ordem dos alertas e a
  escolha do item do banner. A UI não decide nada disso (AGENTS §3, regra 1).

O `Alerta` espelha o tipo B do cap. 3 §3.3.16 (derivado na consulta, não persistido) e fica aqui até a TCV-03/05, que
o move para `src/domain/analise.py` (mudança síncrona na UI, nos testes e na demo; AGENTS §3, regra 7). Acréscimo:
`localizacao_id`, o nó ou trecho onde o elemento do alerta está (os anéis do mapa precisam dele; cap. 4 §4.5.3).

Texto (DF-02; DEC-051; revisão do DF-01, nota b): o serviço devolve **dados**, nunca frases. O campo `mensagem` do
cap. 3 §3.3.16-B ("Texto de DEC-051") é composto pela UI com os textos canônicos de `src/ui/components/textos.py`, a
partir de `tipo`, `elemento_id`, `localizacao_id`, `duracao` (tempo simulado desde `desde`, calculado aqui), `valor` e
`unidade` (leitura suspeita ou inválida) e `estado_item` (status da ocorrência). Assim nenhum texto de interface vive
fora do catálogo único (cap. 4 §4.7).
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
import math
from typing import Literal, Protocol, runtime_checkable

from src.config import SEVERIDADES, Regras
from src.services.proveniencia import Proveniencia


TIPOS_ALERTA = ("sensor_sem_comunicacao", "sensor_intermitente", "leitura_desatualizada", "leitura_suspeita",
                "leitura_invalida", "ocorrencia_aberta", "evento_operacional", "deteccao_experimental",
                "reproducao_falhou")
"""Tipos de alerta do cap. 3 §3.3.16-B."""

ELEMENTOS_ALERTA = ("sensor", "no", "trecho", "bomba", "ocorrencia", "reproducao", "deteccao")

STATUS_CADASTRAIS_SENSOR = ("ativo", "intermitente", "desativado")
STATUS_COMUNICACAO = ("ativo", "intermitente", "sem_comunicacao", "desativado")
STATUS_OCORRENCIA_ABERTA = ("aberta", "em_investigacao")

REGRA_OCORRENCIA_ABERTA = "ocorrencia_aberta_ou_em_investigacao"
REGRA_SENSOR_INTERMITENTE = "status_cadastral_intermitente"
REGRA_REPRODUCAO_FALHOU = "reproducao_em_falhou"

Atualidade = Literal["atual", "desatualizada"]


@dataclass(frozen=True, kw_only=True)
class Alerta:
    """Alerta ativo no instante simulado `avaliado_em` (cap. 3 §3.3.16-B). `id` = `ALR-<tipo>-<elemento_id>`."""

    id: str
    tipo: str
    severidade: str                          # informativo | atencao | alerta | critico (DEC-042)
    setor_id: str
    elemento_tipo: str
    elemento_id: str
    localizacao_id: str | None               # nó ou trecho do elemento (sensor → local; ocorrência → None)
    desde: datetime                          # tempo simulado
    avaliado_em: datetime                    # o "agora" simulado da avaliação
    regra_id: str
    versao_regras: str
    proveniencia: Proveniencia               # herda a classe mais restritiva das entradas (cap. 3 §3.6.2)
    valor: float | None = None               # leitura suspeita/inválida: o valor preservado (DEC-034)
    unidade: str | None = None               # unidade do valor (mca, L/s, m)
    estado_item: str | None = None           # ocorrência: status (aberta | em_investigacao)

    def __post_init__(self) -> None:
        if self.tipo not in TIPOS_ALERTA:
            raise ValueError(f"tipo de alerta desconhecido: {self.tipo!r}")
        if self.severidade not in SEVERIDADES:
            raise ValueError(f"severidade fora de {SEVERIDADES}: {self.severidade!r}")
        if self.elemento_tipo not in ELEMENTOS_ALERTA:
            raise ValueError(f"elemento_tipo fora de {ELEMENTOS_ALERTA}: {self.elemento_tipo!r}")
        if self.id != id_alerta(self.tipo, self.elemento_id):
            raise ValueError("id do alerta deve ser ALR-<tipo>-<elemento_id>")
        for nome in ("desde", "avaliado_em"):
            valor = getattr(self, nome)
            if not isinstance(valor, datetime) or valor.utcoffset() is None:
                raise ValueError(f"{nome} deve ser datetime com timezone")
        if self.desde > self.avaliado_em:
            raise ValueError("desde não pode passar do instante avaliado (RNF-014)")
        if not isinstance(self.proveniencia, Proveniencia):
            raise TypeError("proveniencia deve ser Proveniencia")
        if (self.valor is None) != (self.unidade is None):
            raise ValueError("valor e unidade existem juntos ou faltam juntos")
        if self.valor is not None and (isinstance(self.valor, bool) or not isinstance(self.valor, (int, float))
                                       or not math.isfinite(self.valor)):
            raise ValueError("valor deve ser número finito ou None")
        if self.estado_item is not None and self.tipo != "ocorrencia_aberta":
            raise ValueError("estado_item só existe em alerta de ocorrência")

    @property
    def duracao(self) -> timedelta:
        """Há quanto tempo simulado a situação existe (`avaliado_em − desde`): a UI mostra, não calcula."""
        return self.avaliado_em - self.desde


@runtime_checkable
class AlertService(Protocol):
    """Alertas derivados no instante simulado (cap. 2 §2.5.5; F02). Só consulta: nada é gravado."""

    def derive(self, setor_id: str, instante_referencia: datetime) -> list[Alerta]:
        """Alertas ativos em `instante_referencia` (≤ "agora" da reprodução), na ordem de `ordenar_alertas`.
        Setor desconhecido → `LookupError`; instante além do cursor → `ValueError` (RNF-014)."""
        ...


# --------------------------------------------------------------------------------------------------
# Regras puras (usadas pela demo e, depois, pela implementação real)


def id_alerta(tipo: str, elemento_id: str) -> str:
    """Um alerta ativo por tipo e elemento (cap. 3 §3.3.16-B)."""
    return f"ALR-{tipo}-{elemento_id}"


def _exigir_instante(valor: datetime, nome: str) -> None:
    if not isinstance(valor, datetime) or valor.utcoffset() is None:
        raise ValueError(f"{nome} deve ser datetime com timezone")


def avaliar_atualidade(timestamp: datetime, agora: datetime, regras: Regras) -> Atualidade:
    """`leitura_max_2h` (DEC-036, cap. 3 §3.7.4): `atual` se `agora − timestamp` ≤ limiar, em tempo simulado."""
    _exigir_instante(timestamp, "timestamp")
    _exigir_instante(agora, "agora")
    limiar = timedelta(hours=regras["atualidade"]["limiar_desatualizada_h"])
    return "atual" if agora - timestamp <= limiar else "desatualizada"


def avaliar_comunicacao(ultima_comunicacao: datetime | None, agora: datetime, status_cadastral: str,
                        regras: Regras) -> str:
    """`comunicacao_max_24h` (DEC-036, cap. 3 §3.7.4): `sem_comunicacao` se `agora − ultima_comunicacao` > limiar
    (ou se nunca houve leitura disponível); senão o status cadastral (`ativo`/`intermitente`). `desativado` vem só do
    cadastro e não é reavaliado."""
    _exigir_instante(agora, "agora")
    if status_cadastral not in STATUS_CADASTRAIS_SENSOR:
        raise ValueError(f"status cadastral fora de {STATUS_CADASTRAIS_SENSOR}: {status_cadastral!r}")
    if status_cadastral == "desativado":
        return "desativado"
    if ultima_comunicacao is None:
        return "sem_comunicacao"
    _exigir_instante(ultima_comunicacao, "ultima_comunicacao")
    limiar = timedelta(hours=regras["atualidade"]["limiar_sem_comunicacao_h"])
    return "sem_comunicacao" if agora - ultima_comunicacao > limiar else status_cadastral


SEVERIDADE_POR_TIPO = {
    "sensor_sem_comunicacao": "sensor_sem_comunicacao",
    "sensor_intermitente": "sensor_intermitente",
    "leitura_desatualizada": "leitura_desatualizada",
    "leitura_suspeita": "pressao_negativa_simulada",
    "leitura_invalida": "leitura_invalida",
    "deteccao_experimental": "deteccao_experimental",
    "reproducao_falhou": "reproducao_falhou",
}
"""Tipo de alerta → chave de `[severidade]` (DEC-042). `ocorrencia_aberta` e `evento_operacional` herdam a severidade
do item (com o teto `atencao` para a detecção experimental)."""


def severidade_do_tipo(tipo: str, regras: Regras, *, severidade_item: str | None = None) -> str:
    """Severidade de um alerta pelo tipo (cap. 3 §3.3.16-B; `[severidade]` das regras)."""
    if tipo in ("ocorrencia_aberta", "evento_operacional"):
        if severidade_item not in SEVERIDADES:
            raise ValueError(f"{tipo} exige a severidade do item, em {SEVERIDADES}")
        return severidade_item
    if tipo not in SEVERIDADE_POR_TIPO:
        raise ValueError(f"tipo de alerta desconhecido: {tipo!r}")
    return regras["severidade"][SEVERIDADE_POR_TIPO[tipo]]


def nivel_severidade(severidade: str) -> int:
    """Posição na escala `informativo < atencao < alerta < critico` (DEC-042)."""
    return SEVERIDADES.index(severidade)


def ordenar_alertas(alertas: Iterable[Alerta]) -> list[Alerta]:
    """Ordem de exibição: maior severidade primeiro; depois o mais antigo (`desde`) e o ID."""
    return sorted(alertas, key=lambda alerta: (-nivel_severidade(alerta.severidade), alerta.desde, alerta.id))


def escolher_banner(alertas: Iterable[Alerta], regras: Regras) -> Alerta | None:
    """Item do banner (DEC-042; cap. 3 §3.3.16-B): o alerta de maior severidade, se ela for ≥ `[severidade]
    banner_minimo`; senão None (sem banner, os KPIs ocupam a linha; cap. 4 §4.6.2)."""
    minimo = nivel_severidade(regras["severidade"]["banner_minimo"])
    candidatos = [alerta for alerta in ordenar_alertas(alertas) if nivel_severidade(alerta.severidade) >= minimo]
    return candidatos[0] if candidatos else None


def contar_situacoes(alertas: Iterable[Alerta], regras: Regras) -> int:
    """DF-03 (DEC-042; cap. 4 §4.7, "N situação(ões) exige(m) atenção"): quantos alertas ativos têm severidade ≥
    `[severidade] banner_minimo` — o número do título do banner. Zero ⇔ sem banner (`escolher_banner` → None)."""
    minimo = nivel_severidade(regras["severidade"]["banner_minimo"])
    return sum(nivel_severidade(alerta.severidade) >= minimo for alerta in alertas)
