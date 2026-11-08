# Tarefas: F07 — Priorizar Inspeções e Manutenção

| ID | Tarefa | Responsável | Dependência | Arquivos Esperados | Evidência de Conclusão |
|---|---|---|---|---|---|
| **T07-01** | **Pendente** — `PredictiveFailureModel` (Random Forest / Sobrevivência com horizonte de 12 meses) | Simulação e Análise | `F01`, `contracts/` | `src/analysis/predictive_models.py` | Bloqueada por PND-011 (base temporal elegível) e pela decisão sobre `scikit-learn`; nenhum modelo treinado foi apresentado |
| **T07-02** | **Concluída como heurística transparente (DEC-025)** — `prioritize`/`evaluate` com índice relativo de 12 meses e ajuste de incerteza cadastral | Simulação e Análise | T07-01 | `src/services/priority_service.py` | Fator ausente recebe P75 do setor + ajuste aditivo; incerteza alta/indeterminada nunca abaixo de “media” (`test_priority_incomplete.py`); não é propensão calibrada |
| **T07-03** | **Concluída (heurística)** — explicabilidade por fatores presentes e ausentes | Simulação e Análise | T07-02 | `src/services/priority_service.py` | `AvaliacaoPrioridade` com `FatorPrioridade` (valor normalizado, peso, contribuição), `fatores_ausentes`, `ajuste_incerteza`, recomendação e `incerteza_cadastral` (DEC-014) |
| **T07-04** | **Concluída** — componente `MaintenancePrioritizer` na Tela 1 | Interface | T07-03, DEC-005 | `src/ui/maintenance_prioritizer.py` | Tabela ordenável com índice, categoria, selo “Incerteza Elevada — Cadastro Incompleto”, fatores ausentes, filtro e detalhamento; “Ver trecho no mapa” (AppTest `test_ranking_preventivo_f07_na_tela1_sem_rebaixar_incompletos`) |
| **T07-05** | **Concluída** — camada de prioridade preventiva no mapa | Interface | T07-04, T02-04 | `src/ui/schematic_map.py` | Toggle na Tela 1: cores por categoria, tracejado para incerteza elevada, seleção dourada preservada |
| **T07-06** | **Parcial** — inspeção de pesos e contribuições | Interface | T07-04 | `src/ui/maintenance_prioritizer.py` | Tabela de fatores com peso/contribuição por trecho; sem simulação de sensibilidade interativa |
| **T07-07** | **Concluída** — validar critério canônico **CA-009** | Validação | T07-02 | `tests/test_priority_incomplete.py` | T-015 sem material/ano/histórico não vai para o fim nem para faixa baixa; selo, fatores ausentes nominais, ajuste_incerteza > 0 e orientação de cadastro/inspeção; omitir dado nunca reduz o índice |
| **T07-08** | **Pendente** — divisão temporal e explicabilidade do modelo treinado | Validação | T07-01, T07-03 | `tests/test_priority_explain.py` | Depende de T07-01/PND-011 |

Atualização 2026-11-08 (branch `feature/f07-priorizacao-preventiva`, DEC-025): ranking
preventivo por **heurística transparente** (pesos declarados), não pelo modelo
treinado da DEC-008 — que permanece pendente (T07-01/T07-08, PND-011).
