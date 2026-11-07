# Tarefas: F05 — Comparação de Cenários

Continuidade da Tela 2 **somente especificada** nesta entrega. T05-08 a T05-12
permanecem pendentes; a navegação mapa → ficha → detalhe implementada pertence
à Tela 1 e não comprova execução de simulações a partir do snapshot.
Os critérios abaixo são condições futuras de conclusão, não resultados de testes.

| ID | Tarefa | Responsável | Dependência | Arquivos Esperados | Evidência de Conclusão |
|---|---|---|---|---|---|
| **T05-01** | Definir interface abstrata `SimulationAdapter` e estruturas de alteração | Simulação e Análise | `contracts/README.md` | `src/simulation/adapter_interface.py` | Classes com tipagem estrita e documentação |
| **T05-02** | Implementar adaptador Net3/WNTR e consulta de resultados preparados | Simulação e Análise | T05-01, Net3 | `src/simulation/wntr_adapter.py` | Retorna resultados com proveniência Net3/WNTR; mock data complementar permanece identificada |
| **T05-03** | Implementar `SimulationService` com clonagem imutável de cenários | Simulação e Análise | T05-02 | `src/services/simulation_service.py` | Teste confirmando integridade do cenário base |
| **T05-04** | Implementar função de cálculo de deltas espaciais e temporais ($\Delta P, \Delta Q$) | Simulação e Análise | T05-03 | `src/services/scenario_diff.py` | Testes com tolerância numérica adequada |
| **T05-05** | Desenvolver componente `ScenarioComparator` para a Tela 2 | Interface | T05-03, DEC-005 | `src/ui/scenario_comparator.py` | Visualização comparativa lado a lado |
| **T05-06** | Integrar renderização de deltas hidráulicos no mapa | Interface | T05-05, T02-04 | `src/ui/map_viewer.py` | Mapa exibe gradiente de diferenças por cor |
| **T05-07** | Implementar e validar tratamento de cenário pendente (**CA-006**) | Validação | T05-05 | `tests/test_scenario_pending.py` | Critério CA-006 verificado com teste automatizado |
| **T05-08** | Pendente — criar entrada da Tela 2 a partir do snapshot selecionado na Tela 1 | Interface/Simulação | T03-01, T05-03 | `src/ui/scenario_entry.py` | Ação “Simular a partir deste instante” captura replay_id, dataset_id, preparation_id/hash, sample_index, simulated_at, pipe_id e ocorrência quando existente; abre o mesmo mapa/trecho e fixa a origem mesmo com monitoramento avançando |
| **T05-09** | Pendente — reconstituir condições hidráulicas do instante de origem | Simulação e Análise | T05-02, T05-08 | `src/simulation/snapshot_state.py` | Verifica tanques, contornos, estados/configurações, demandas, controles/padrões/relógio e motor; valida aquecimento/checkpoint ou execução pareada conforme spec 4.2; referência reproduz a amostra em tolerância previamente documentada, sem ler futuro; impossibilidade bloqueia o cenário |
| **T05-10** | Pendente — implementar intervenção compatível de estado de bomba | Simulação e Análise | T05-09 | `src/simulation/wntr_adapter.py` | Enumera bombas existentes; intervenção mínima ligada/desligada e precedência de controles revisadas antes de executar; velocidade relativa só se suportada/verificada; rejeita IDs/parâmetros inválidos; aplica mudança apenas à cópia em t_origem |
| **T05-11** | Pendente — executar cenário e comparar referência versus alternativa | Simulação e Análise | T05-04, T05-10 | `src/services/simulation_service.py`, `src/ui/scenario_comparator.py` | Execuções/versões próprias e mesmo instante/horizonte/passo; exibe Q e ΔQ em L/s por trecho, P e ΔP em mca por nó, falhas/limitações explícitas; não publica resultados no replay observado |
| **T05-12** | Pendente — validar continuidade Tela 1 → Tela 2 e isolamento | Validação | T05-08 a T05-11 | `tests/test_scenario_from_monitoring.py` | CA-020: monitoramento avançando não altera snapshot do cenário; entrada/retorno preservam seleção; intervenção/cálculo não alteram referência, cursor, liberações, dados, alertas ou histórico da Tela 1; casos de snapshot incompleto/reconstituição impossível rejeitados |
