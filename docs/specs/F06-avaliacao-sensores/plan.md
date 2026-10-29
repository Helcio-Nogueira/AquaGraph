# Plano de Implementação: F06 — Avaliar Pontos de Medição

| Campo | Valor |
|---|---|
| **Feature** | F06 |
| **Componentes Afetados** | `SensorPlanner`, `SensorEvaluationService`, `DataStore` |
| **Status** | Aprovado |

---

## 1. Contratos e Interfaces de Software

### Serviço `SensorEvaluationService`
```python
class SensorEvaluationService:
    def evaluate_virtual_sensor(
        self,
        node_id: str,
        tipo_sensor: str,
        cenario_ids: list[str],
        limiar_discriminacao_mca: float = 0.5
    ) -> RecomendacaoSensor:
        """Calcula a capacidade do sensor virtual de discriminar os cenários selecionados."""
        ...
```

---

## 2. Abordagem de Cálculo (Etapa A vs Etapas Posteriores)
- **Etapa A (MVP):** Avaliação de delta entre curvas temporais dos mocks ilustrativos nos pontos candidatos. Se $|\Delta P| < \text{limiar}$, emite `sem_ganho = true`.
- **Etapas B/C:** Integração com matriz de sensibilidade hidráulica gerada via simulações perturbativas no WNTR.

---

## 3. Validação
- Teste unitário verificando que a inclusão de sensor virtual com `virtual = true` não altera o dicionário de parâmetros hidráulicos do cenário.
- Teste do critério CA-008 com nó insensível.

