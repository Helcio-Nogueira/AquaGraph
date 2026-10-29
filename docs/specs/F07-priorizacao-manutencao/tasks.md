# Tarefas: F07 — Priorizar Inspeções e Manutenção

| ID | Tarefa | Responsável | Dependência | Arquivos Esperados | Evidência de Conclusão |
|---|---|---|---|---|---|
| **T07-01** | Implementar `PriorityCalculationService` com fórmula provisória ponderada | Simulação e Análise | `F01`, `contracts/` | `src/services/priority_service.py` | Métodos de cálculo com pesos configuráveis |
| **T07-02** | Implementar rotina de ajuste de incerteza para fatores ausentes | Simulação e Análise | T07-01 | `src/services/priority_service.py` | Trechos incompletos pontuam com alerta de incerteza |
| **T07-03** | Estruturar explicabilidade com lista de fatores presentes e ausentes | Simulação e Análise | T07-02 | `src/services/priority_service.py` | Objeto `AvaliacaoPrioridade` populado integralmente |
| **T07-04** | Construir componente `MaintenancePrioritizer` na Tela 1 | Interface | T07-03, DEC-005 | `src/ui/maintenance_prioritizer.py` | Tabela com filtros, ordenação e badges de incerteza |
| **T07-05** | Integrar camada de prioridade preventiva no `MapViewer` | Interface | T07-04, T02-04 | `src/ui/map_viewer.py` | Tubulações coloridas pela faixa de prioridade preventiva |
| **T07-06** | Adicionar painel de ajuste interativo de pesos para o operador | Interface | T07-04 | `src/ui/priority_config.py` | Sliders de pesos que recalculam a fila em tempo real |
| **T07-07** | Validar critério canônico **CA-009** (evidências insuficientes) | Validação | T07-02 | `tests/test_priority_incomplete.py` | Suíte de testes verificando não-rebaixamento por omissão |
| **T07-08** | Testar explicabilidade e auditoria de posições do ranking | Validação | T07-03 | `tests/test_priority_explain.py` | Teste garantindo presença dos fatores em cada registro |

