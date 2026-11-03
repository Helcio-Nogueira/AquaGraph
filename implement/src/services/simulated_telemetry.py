"""DF-01 (cap. 2 §2.5.5; cap. 3 §3.3.9, §3.7 e §3.8.6; DEC-034, DEC-035, DEC-036, DEC-054): telemetria simulada da
Tela 1 — Protocolo `SimulatedTelemetryService`, DTO `LeituraTelemetria` e a regra pura de validade física.

A UI consome `readings` (série do sensor no painel de detalhes e quádrupla da leitura; cap. 4 §4.6.2). Nesta fase, o
perfil `demo` (`src/demo/`) o implementa sobre a `reference-v1` em memória; a implementação real (TNET3-12) entra
neste módulo, grava as leituras na ingestão (`ingerir`, chamado pelo handler `liberacao_replay` no worker — por isso
fora deste Protocolo, que é só o que a UI consome) e substitui a demo sem reescrever telas (DEC-054, item 4).

Regras (cap. 3 §3.7.2 e §3.8.6; RNF-014):
- só leituras até o cursor da reprodução ativa; antes da primeira amostra não há "agora" e a lista é vazia;
- valor = série da `reference-v1` no elemento do sensor, sem ruído, com a orientação do sensor (`sentido_positivo`);
  lacuna = `valor` None, `disponibilidade` `indisponivel`, `validade` `nao_verificada` (nunca zero);
- a atualidade é **reavaliada** no "agora" simulado corrente (`atualidade_avaliada_em`), não no instante da leitura;
- pressão simulada negativa: valor preservado, `validade` `suspeita` e nota (DEC-034).

`LeituraTelemetria` espelha a `Leitura` v2 do contrato (cap. 3 §3.3.9; origem `simulada`, `valor` None na lacuna,
`atualidade_avaliada_em`, `indice_amostra`, `preparacao_id`, `proveniencia`), que o `src/domain/models.py` v1 ainda não
representa; a TCV-04/05 cria a `Leitura` v2 no domínio e o Protocolo passa a devolvê-la (mudança síncrona).
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
import math
from typing import Protocol, runtime_checkable

from src.config import Regras
from src.services.proveniencia import FONTES, Proveniencia


ORIGENS_LEITURA = ("medida", "simulada", "estimada", "interpolada", "default")
DISPONIBILIDADES = ("disponivel", "indisponivel")
VALIDADES = ("valida", "suspeita", "invalida", "nao_verificada")
ATUALIDADES = ("atual", "desatualizada")
GRANDEZAS_SENSOR = {"pressao": ("pressão", "mca"), "vazao": ("vazão", "L/s"), "nivel": ("nível", "m")}
"""Tipo do sensor → (grandeza observada, unidade) (cap. 3 §3.3.8)."""

NOTA_PRESSAO_NEGATIVA = "pressão negativa em regime de demanda fixa (DDA); valor do modelo preservado"
NOTA_NIVEL_FORA_DA_FAIXA = "nível fora da faixa operacional do tanque no modelo"


@dataclass(frozen=True, kw_only=True)
class LeituraTelemetria:
    """Uma leitura de sensor (Leitura v2, cap. 3 §3.3.9). Réplica: `L-<sensor>-<indice:03d>`; borda:
    `L-<sensor>-M<horas:02d>` (`indice_amostra` None)."""

    id: str
    sensor_id: str
    timestamp: datetime                      # tempo simulado (réplica) ou instante sintético anterior (borda)
    valor: float | None                      # None ⇔ indisponivel
    unidade: str
    origem: str                              # simulada (réplica) | estimada (borda sintética)
    disponibilidade: str
    validade: str                            # indisponivel ⇒ nao_verificada
    atualidade: str                          # reavaliada em atualidade_avaliada_em
    atualidade_regra: str                    # leitura_max_2h
    atualidade_avaliada_em: datetime         # "agora" simulado da consulta
    indice_amostra: int | None
    preparacao_id: str | None
    qualidade_notas: str | None
    fonte: str                               # replay_net3 | mock_scada
    proveniencia: Proveniencia

    def __post_init__(self) -> None:
        if self.origem not in ORIGENS_LEITURA:
            raise ValueError(f"origem fora de {ORIGENS_LEITURA}: {self.origem!r}")
        if self.disponibilidade not in DISPONIBILIDADES or self.validade not in VALIDADES \
                or self.atualidade not in ATUALIDADES:
            raise ValueError("disponibilidade, validade ou atualidade fora do vocabulário (cap. 3 §3.3.9)")
        if (self.valor is None) != (self.disponibilidade == "indisponivel"):
            raise ValueError("valor None ⇔ disponibilidade indisponivel (cap. 3 §3.3.9)")
        if self.valor is not None and (isinstance(self.valor, bool) or not isinstance(self.valor, (int, float))
                                       or not math.isfinite(self.valor)):
            raise ValueError("valor deve ser número finito ou None")
        if (self.disponibilidade == "indisponivel") != (self.validade == "nao_verificada"):
            raise ValueError("indisponivel ⇔ validade nao_verificada (cap. 3 §3.3.9)")
        if self.validade == "suspeita" and not self.qualidade_notas:
            raise ValueError("leitura suspeita exige qualidade_notas (cap. 3 §3.3.9)")
        for nome in ("timestamp", "atualidade_avaliada_em"):
            valor = getattr(self, nome)
            if not isinstance(valor, datetime) or valor.utcoffset() is None:
                raise ValueError(f"{nome} deve ser datetime com timezone")
        if self.timestamp > self.atualidade_avaliada_em:
            raise ValueError("leitura posterior ao instante avaliado (RNF-014)")
        if self.fonte not in FONTES:
            raise ValueError(f"fonte fora do vocabulário: {self.fonte!r}")
        if not isinstance(self.proveniencia, Proveniencia):
            raise TypeError("proveniencia deve ser Proveniencia")

    @property
    def idade(self) -> timedelta:
        """Tempo simulado entre a leitura e o "agora" da avaliação (DF-02): a duração de "Desatualizada há …"
        vem daqui, do serviço, e não de um cálculo na UI (cap. 4 §4.2.4)."""
        return self.atualidade_avaliada_em - self.timestamp


@runtime_checkable
class SimulatedTelemetryService(Protocol):
    """Leituras dos sensores do catálogo até o cursor (cap. 2 §2.5.5, parte consumida pela UI)."""

    def readings(self, sensor_id: str, *, ate_indice: int | None = None) -> list[LeituraTelemetria]:
        """Leituras do sensor, por instante crescente: a borda sintética (se houver) e as da réplica até
        `min(ate_indice, cursor)` (um índice além do cursor não aparece; RNF-014). Sensor desconhecido →
        `LookupError`; antes da primeira amostra → lista vazia."""
        ...


def validar_valor_simulado(tipo_sensor: str, valor: float, regras: Regras, *, nivel_min_m: float | None = None,
                           nivel_max_m: float | None = None) -> tuple[str, str | None]:
    """Validade de um valor simulado e a nota (DEC-034; `[validacao_fisica]` das regras; cap. 3 §3.9.1).

    Pressão abaixo de `pressao_simulada_minima_valida_mca` → `suspeita` (valor preservado). Nível de tanque fora de
    `[nivel_min_m, nivel_max_m]` por até `nivel_tanque_tolerancia_m` → `suspeita`; além disso → `invalida`. Os demais
    casos → `valida` (as faixas de dado real, `pressao_real_*`, não valem para dado simulado).
    """
    fisica = regras["validacao_fisica"]
    if tipo_sensor == "pressao" and valor < fisica["pressao_simulada_minima_valida_mca"]:
        return "suspeita", NOTA_PRESSAO_NEGATIVA
    if tipo_sensor == "nivel" and nivel_min_m is not None and nivel_max_m is not None:
        fora = max(nivel_min_m - valor, valor - nivel_max_m, 0.0)
        if fora > fisica["nivel_tanque_tolerancia_m"]:
            return "invalida", NOTA_NIVEL_FORA_DA_FAIXA
        if fora > 0:
            return "suspeita", NOTA_NIVEL_FORA_DA_FAIXA
    return "valida", None
