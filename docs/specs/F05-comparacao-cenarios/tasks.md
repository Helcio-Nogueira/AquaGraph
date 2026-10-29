# Tarefas: F05 — Comparação de Cenários

| ID | Tarefa | Responsável | Dependência | Arquivos Esperados | Evidência de Conclusão |
|---|---|---|---|---|---|
| **T05-01** | Definir interface abstrata `SimulationAdapter` e estruturas de alteração | Simulação e Análise | `contracts/README.md` | `src/simulation/adapter_interface.py` | Classes com tipagem estrita e documentação |
| **T05-02** | Implementar `MockSimulationAdapter` para carregar dados ilustrativos no MVP | Simulação e Análise | T05-01, mocks | `src/simulation/mock_adapter.py` | Retorna resultados com `origem = "ilustrativo"` |
| **T05-03** | Implementar `SimulationService` com clonagem imutável de cenários | Simulação e Análise | T05-02 | `src/services/simulation_service.py` | Teste confirmando integridade do cenário base |
| **T05-04** | Implementar função de cálculo de deltas espaciais e temporais ($\Delta P, \Delta Q$) | Simulação e Análise | T05-03 | `src/services/scenario_diff.py` | Testes com tolerância numérica adequada |
| **T05-05** | Desenvolver componente `ScenarioComparator` para a Tela 2 | Interface | T05-03, DEC-005 | `src/ui/scenario_comparator.py` | Visualização comparativa lado a lado |
| **T05-06** | Integrar renderização de deltas hidráulicos no mapa | Interface | T05-05, T02-04 | `src/ui/map_viewer.py` | Mapa exibe gradiente de diferenças por cor |
| **T05-07** | Implementar e validar tratamento de cenário pendente (**CA-006**) | Validação | T05-05 | `tests/test_scenario_pending.py` | Critério CA-006 verificado com teste automatizado |

