# Tarefas: F06 — Avaliar Pontos de Medição

Atualização 2026-11-10 (branch `feature/f06-sensores-virtuais`, DEC-030 provisória):
T06-01 a T06-06 concluídas no recorte MVP Net3 sintético. Os cenários são duas
hipóteses executadas na sessão da Tela 2 pelo serviço F05 (`Cenario` não é
persistido — DEC-024). O posicionamento é por seleção múltipla, clique no mapa do
resultado e sugestões ponto a ponto. O CA-016 cita T06-08, que não está
cadastrada: avaliação em cenários independentes segue pendente.

| ID | Tarefa | Responsável | Dependência | Arquivos Esperados | Evidência de Conclusão |
|---|---|---|---|---|---|
| **T06-01** | **Concluída** — `SensorEvaluationService` e regras de ganho de discriminação | Simulação e Análise | `F05`, `contracts/` | `src/services/sensor_evaluation.py` | `simulate_hypotheses` (detecção ou discriminação via `run_scenario`) + `evaluate_sensors`/`evaluate_virtual_sensor`; maior \|Δ\| e instante por sensor, limiares configuráveis (padrão 0,5 mca / 1,0 L/s), ganho `min(1, \|Δ\|/(5·L))`, prioridade e 5 sugestões ponto a ponto sobre 92 junções + 117 tubulações; controles divergentes sinalizados (`test_controles_que_divergem_entre_hipoteses_sao_sinalizados`, `test_regra_do_ganho_nos_limites`, `test_sugestoes_ponto_a_ponto_sobre_toda_a_rede`) |
| **T06-02** | **Concluída** — identificação de caso "sem ganho" | Simulação e Análise | T06-01 | `src/services/sensor_evaluation.py`, `src/domain/models.py` | `RecomendacaoSensor.sem_ganho` (contrato 2.12) com invariantes; \|Δ\| < limiar gera `sem_ganho = true`, ganho 0, prioridade baixa e justificativa CA-008 com contexto topológico (`element_catalog` em `src/simulation/scenario_runner.py`) |
| **T06-03** | **Concluída** — componente `SensorPlanner` na Tela 2 | Interface | T06-01, DEC-005 | `src/ui/sensor_planner.py`, `src/ui/scenario_entry.py`, `src/ui/schematic_map.py` | Terceira opção “Sensores novos (virtuais)”; seleção múltipla, clique no mapa do resultado e botões de sugestão posicionam sensores; pendente antes de executar (CA-006); mapa `sensor_map_figure` por classe de ganho com S1–S5; tabela, curvas H1 × H2 e JSON (`test_sensor_planner_app.py`, AppTest com PostgreSQL real; clique conferido no navegador) |
| **T06-04** | **Concluída** — justificativas, limitações e ausências na recomendação | Interface | T06-03 | `src/ui/sensor_planner.py`, `src/services/sensor_evaluation.py` (`transparency`) | Painel ao lado do mapa: justificativa por sensor, método/regra, limitações (acústica, limiar assumido, demand-driven, sem otimização combinatória, CA-016 pendente, dados sintéticos) e ausências (sem sensores físicos Net3; 6 acústicos mock desativados) (`test_transparencia_lista_limitacoes_e_ausencias`) |
| **T06-05** | **Concluída** — teste do critério canônico **CA-008** (sensor sem ganho) | Validação | T06-02 | `tests/test_sensor_no_gain.py` | Amostra 5, vazamento 10 L/s no trecho 101, 6 h: pressão no nó 60 \|ΔP\| máx. 0,0033 mca → `sem_ganho = true`; vazão no ramal 233 \|ΔQ\| 0 L/s → `sem_ganho = true`; vazão no trecho 101 \|ΔQ\| 5,009 L/s → ganho 1,0, alta; pressão no nó 101 com 30 L/s 1,170 mca → ganho 0,468, média |
| **T06-06** | **Concluída** — invariante: sensor virtual não altera parâmetros físicos | Validação | T06-01 | `tests/test_virtual_sensor_invariance.py` | Listas de sensores diferentes (nenhum, um, todos, com duplicata) nas duas modalidades produzem séries, verificação, estado na origem e intervenção idênticos; INP, origem e parâmetros WNTR do modelo inalterados; avaliação é função pura sobre as hipóteses |

