# Tarefas: F05 — Comparação de Cenários

Atualização 2026-11-08 (branch `feature/f05-tela2-simulacao`, DEC-024): T05-08 a
T05-12 implementadas no recorte mínimo da spec §4.1/§4.2 — execução pareada
WNTR/EPANET 2.2 desde t=0, bomba 10 e vazamento hipotético no ponto médio do
trecho, comparação ΔP/ΔQ e isolamento CA-020. Arquivos efetivos diferem dos
esperados: `src/simulation/scenario_runner.py` (T05-09/T05-10, no lugar de
`snapshot_state.py`/`wntr_adapter.py`), `src/services/scenario_service.py`
(orquestração), `src/services/scenario_diff.py` (T05-04) e
`src/ui/scenario_entry.py` (T05-05/T05-06/T05-08). T05-01–T05-03 (interfaces
abstratas e clonagem de `Cenario`) e T05-07 completo (ação “Carregar Resultado
Ilustrativo”) seguem pendentes; a Tela 2 exibe “Resultado Pendente de Execução”
sem zeros antes de executar.

Atualização 2026-11-10 (branch `feature/ui-explicacoes-visual`): explicações (TUI-01),
revisão visual (TUI-02) e tabelas numéricas ordenáveis (code review) na Tela 2, sem mudar
T05-08 a T05-12. A Tela 2 ganhou a terceira opção "Sensores novos (virtuais)" (F06). Ver
spec §9.

| ID | Tarefa | Responsável | Dependência | Arquivos Esperados | Evidência de Conclusão |
|---|---|---|---|---|---|
| **T05-01** | Definir interface abstrata `SimulationAdapter` e estruturas de alteração | Simulação e Análise | `contracts/README.md` | `src/simulation/adapter_interface.py` | Classes com tipagem estrita e documentação |
| **T05-02** | Implementar adaptador Net3/WNTR e consulta de resultados preparados | Simulação e Análise | T05-01, Net3 | `src/simulation/wntr_adapter.py` | Retorna resultados com proveniência Net3/WNTR; mock data complementar permanece identificada |
| **T05-03** | Implementar `SimulationService` com clonagem imutável de cenários | Simulação e Análise | T05-02 | `src/services/simulation_service.py` | Teste confirmando integridade do cenário base |
| **T05-04** | Implementar função de cálculo de deltas espaciais e temporais ($\Delta P, \Delta Q$) | Simulação e Análise | T05-03 | `src/services/scenario_diff.py` | Testes com tolerância numérica adequada |
| **T05-05** | Desenvolver componente `ScenarioComparator` para a Tela 2 | Interface | T05-03, DEC-005 | `src/ui/scenario_comparator.py` | Visualização comparativa lado a lado |
| **T05-06** | Integrar renderização de deltas hidráulicos no mapa | Interface | T05-05, T02-04 | `src/ui/map_viewer.py` | Mapa exibe gradiente de diferenças por cor |
| **T05-07** | Implementar e validar tratamento de cenário pendente (**CA-006**) | Validação | T05-05 | `tests/test_scenario_pending.py` | Critério CA-006 verificado com teste automatizado |
| **T05-08** | **Concluída** — entrada da Tela 2 a partir do snapshot selecionado na Tela 1 | Interface/Simulação | T03-01, T05-03 | `src/ui/scenario_entry.py`, `src/services/scenario_service.py` | Botão “Simular intervenção a partir deste instante” captura replay_id, dataset_id, preparation_id/hash, sample_index, simulated_at e pipe_id; cópia imutável mesmo com o monitoramento avançando (`test_origem_e_copia_imutavel_do_snapshot_liberado`, AppTest CA-020). Ocorrência de origem: inexistente (F04/F10 pendentes), não inventada |
| **T05-09** | **Concluída (execução pareada)** — reconstituir condições hidráulicas do instante de origem | Simulação e Análise | T05-02, T05-08 | `src/simulation/scenario_runner.py` | Hash/motor/passo verificados; referência reproduz a amostra liberada (tolerância 0,001 mca e 0,001 L/s, observado 0 mca / ≤3e-5 L/s); pré-origem coincide (tolerância 0,01, ruído do vazamento ≤3,7e-3 L/s); estado na origem registrado (opções, tanques, reservatórios, bombas, controles); divergência ou snapshot incompleto bloqueiam (`test_amostra_divergente_bloqueia_reconstituicao`, `test_snapshot_incompleto_fica_pendente_com_motivo`) |
| **T05-10** | **Concluída (ligada/desligada)** — intervenção de estado de bomba | Simulação e Análise | T05-09 | `src/simulation/scenario_runner.py` | Enumera bombas 10 e 335; precedência: intervenção prevalece sobre controles por horário posteriores (bomba 10); manter estado só se houver controle no horizonte; 335 bloqueada por controles condicionais; IDs/estados inválidos rejeitados; velocidade relativa não suportada. Vazamento hipotético (demanda no ponto médio) em trechos abertos sem controle/retenção; horizonte de 0 a 24 h, dentro das 168 h do modelo |
| **T05-11** | **Concluída** — executar cenário e comparar referência versus alternativa | Simulação e Análise | T05-04, T05-10 | `src/services/scenario_service.py`, `src/services/scenario_diff.py`, `src/ui/scenario_entry.py` | Execução/versão próprias, mesmo instante/horizonte/passo; Q/ΔQ (L/s) por ligação e P/ΔP (mca) por nó, mapa de ΔP e curvas; resultados só na sessão |
| **T05-12** | **Concluída** — validar continuidade Tela 1 → Tela 2 e isolamento | Validação | T05-08 a T05-11 | `tests/test_scenario_from_monitoring.py` | CA-020: monitoramento avançando não altera a origem; execução não altera cursor, revisão, liberações nem snapshot da Tela 1; retorno preserva reprodução, trecho e instante (AppTest com PostgreSQL real) |
