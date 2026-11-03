"""T00-18 (cap. 2 §2.4; DEC-032, item 4; C-33): os cinco motores da Camada 4 como Protocolos.

Os motores de `contracts/README.md` §5.2 não viram classes próprias: cada um é uma porta
(Protocolo) implementada por um serviço de feature (tabela do cap. 2 §2.4, reproduzida em
`EQUIVALENCIA`). Quem consome um motor depende só do Protocolo; a raiz de composição
(`src/bootstrap.py`) liga a implementação quando o serviço existir.

As assinaturas são as do contrato v2 (cap. 3 §3.3.17). Em relação ao texto atual (v1) de
`contracts/README.md` §5.2, mudam só `ObservabilityEngine` (`node_id` → `localizacao_id`, tipo
fechado e `horizonte`, TCV-09) e `SimulationEngine` (`limite_amostra` e um `ResultadoSimulacao` por
execução, TCV-03); o contrato é atualizado nessas tarefas, não aqui.

Tipos ainda inexistentes no domínio (`TIPOS_PENDENTES`) aparecem como anotações adiadas (texto),
graças ao `from __future__ import annotations`; a tarefa que cria cada tipo passa a importá-lo aqui.
O `tests/test_repositorios_memoria.py` verifica que nenhum outro nome fica sem resolver.
"""

from __future__ import annotations

from datetime import datetime
from types import MappingProxyType
from typing import Literal, Protocol, runtime_checkable

from src.domain.models import AvaliacaoPrioridade, Ocorrencia, RecomendacaoSensor, ResultadoSimulacao


TIPOS_PENDENTES = MappingProxyType({
    "IntervaloTempo": "TCV-02.a",      # DEC-032, grupo l
    "ResultadoDeteccao": "TCV-10",     # DEC-032, grupo l; DEC-049
})
"""Tipo do contrato v2 ainda não criado em `src/domain/` → tarefa que o cria."""


@runtime_checkable
class DiagnosticEngine(Protocol):
    """Motor A (4-A Diagnóstico; F04). Invariante: hipóteses indistinguíveis marcadas (CA-007)."""

    def analyze_anomalies(self, setor_id: str, janela_tempo: IntervaloTempo) -> list[Ocorrencia]:
        ...


@runtime_checkable
class ObservabilityEngine(Protocol):
    """Motor B (4-B Observabilidade; F06). Sensor virtual nunca vira `Sensor` (CA-008)."""

    def evaluate_virtual_sensor(self, localizacao_id: str, tipo_sensor: Literal["pressao", "vazao"],
                                cenario_ids: list[str], horizonte: IntervaloTempo) -> RecomendacaoSensor:
        ...


@runtime_checkable
class RiskEngine(Protocol):
    """Motor C (4-C Risco; F07). Só dados disponíveis em `reference_time` (CA-009)."""

    def calculate_preventive_priorities(self, setor_id: str, reference_time: datetime,
                                        model_version: str) -> list[AvaliacaoPrioridade]:
        ...


@runtime_checkable
class LeakDetectionEngine(Protocol):
    """Motor D (F10, experimental). Sem rótulos nem dados posteriores à inferência (CA-014, CA-015)."""

    def detect_and_localize(self, setor_id: str, observation_window: IntervaloTempo,
                            model_version: str) -> ResultadoDeteccao:
        ...


@runtime_checkable
class SimulationEngine(Protocol):
    """Motor E (4-D Simulação; F05). Série limitada a `limite_amostra` (DEC-043)."""

    def run_simulation(self, cenario_id: str, limite_amostra: int) -> ResultadoSimulacao:
        ...


EQUIVALENCIA = MappingProxyType({
    # motor: (implementação prevista, módulo, tarefas) — cap. 2 §2.4
    "DiagnosticEngine": ("OccurrenceInvestigationService", "src/services/occurrence_investigation.py", "T04-01, T04-08"),
    "ObservabilityEngine": ("SensorEvaluationService", "src/services/sensor_evaluation.py", "T06-01, T06-02"),
    "RiskEngine": ("PriorityCalculationService", "src/services/priority_service.py", "T07-01..03"),
    "LeakDetectionEngine": ("LeakDetectionService", "src/services/leak_detection_service.py", "T10-02..04"),
    "SimulationEngine": ("SimulationService", "src/services/simulation_service.py", "T05-01..04"),
})
"""Motor do contrato → serviço que o implementa (cap. 2 §2.4). Nenhum serviço existe ainda."""

MOTORES = MappingProxyType({
    "DiagnosticEngine": DiagnosticEngine,
    "ObservabilityEngine": ObservabilityEngine,
    "RiskEngine": RiskEngine,
    "LeakDetectionEngine": LeakDetectionEngine,
    "SimulationEngine": SimulationEngine,
})
