# Plano de Implementação: F05 — Comparação de Cenários

| Campo | Valor |
|---|---|
| **Feature** | F05 |
| **Componentes Afetados** | `ScenarioComparator`, `SimulationService`, `SimulationAdapter`, `DataStore` |
| **Status** | Aprovado |

---

## 1. Contratos e Interfaces de Software

### Interface `SimulationAdapter`
```python
from abc import ABC, abstractmethod
from typing import List
from src.domain.models import Cenario, ResultadoSimulacao

class SimulationAdapter(ABC):
    @abstractmethod
    def execute_or_load(self, cenario: Cenario) -> List[ResultadoSimulacao]:
        """Executa a simulação ou carrega resultados ilustrativos."""
        pass
```

### Serviço `SimulationService`
```python
class SimulationService:
    def create_alternative_scenario(self, base_id: str, nome: str, alteracoes: list) -> Cenario: ...
    def execute_scenario(self, cenario_id: str) -> list[ResultadoSimulacao]: ...
    def compare_scenarios(self, ref_id: str, alt_id: str) -> dict: ...
```

---

## 2. Dependências
- `F01`: Modelos de domínio (`Cenario`, `ResultadoSimulacao`, `AlteracaoCenario`) e persistência básica.
- `DEC-003`: Estratégia de transição mock ilustrativo (Etapa A) $\to$ WNTR (Etapa B).

---

## 3. Validação
- Teste unitário de imutabilidade do cenário de referência.
- Teste de cálculo diferencial elemento a elemento ($\Delta P = P_{alt} - P_{ref}$).
- Teste de interface para o critério canônico CA-006 (tratamento de estado pendente).

