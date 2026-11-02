# Tarefas: F06 — Avaliar Pontos de Medição

> **Caminhos relativos a `implement/` (DEC-024).** `src/…` = `implement/src/…` e `tests/…` = `implement/tests/…`; os componentes de UI citados como `src/ui/<componente>.*` ficam em `implement/src/ui/components/<componente>.py`; `contracts/` e `mocks/` continuam na raiz do repositório (`docs/plano/02-arquitetura.md` §2.2.6).

| ID | Tarefa | Responsável | Dependência | Arquivos Esperados | Evidência de Conclusão |
|---|---|---|---|---|---|
| **T06-01** | Implementar `SensorEvaluationService` e regras de ganho de discriminação | Simulação e Análise | `F05`, `contracts/` | `src/services/sensor_evaluation.py` | Métodos de avaliação com limiares configuráveis |
| **T06-02** | Implementar rotina de identificação de caso "sem ganho" | Simulação e Análise | T06-01 | `src/services/sensor_evaluation.py` | Geração de `RecomendacaoSensor` com `sem_ganho = true` |
| **T06-03** | Desenvolver componente `SensorPlanner` na Tela 2 | Interface | T06-01, DEC-005 | `src/ui/sensor_planner.py` | Interface permitindo clique no mapa para posicionar sensor |
| **T06-04** | Exibir justificativas, limitações e ausências na recomendação | Interface | T06-03 | `src/ui/sensor_planner.py` | Painel textual detalhado ao lado do mapa |
| **T06-05** | Teste de unidade para critério canônico **CA-008** (sensor sem ganho) | Validação | T06-02 | `tests/test_sensor_no_gain.py` | Suíte de testes verificando alerta de insensibilidade |
| **T06-06** | Teste de invariante: sensor virtual não altera parâmetros físicos | Validação | T06-01 | `tests/test_virtual_sensor_invariance.py` | Teste garantindo imutabilidade hidráulica |

