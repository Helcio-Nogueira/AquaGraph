# Tarefas: F07 — Priorizar Inspeções e Manutenção

## Correção autorizada em 2026-11-09 — T07-02/T07-07 reabertas e corrigidas

O PO solicitou corrigir os achados A1–A3 da revisão técnica, sem integrar branches.
T07-02 e T07-07 foram reabertas: o teste anterior cobria somente omissão de
valores favoráveis, e P75 não impedia rebaixamento de ativo desfavorável.
Após a reabertura, a correção usa o limite superior normalizado (1,0) para fator ausente,
manter o ajuste aditivo e identificar a heurística como v2. Inspeção inconclusiva
ou manutenção sem evento de falha não comprova zero falhas. A classificação de
incerteza deve usar `completo`, conforme o enum canônico, e nenhuma leitura
ausente deve resultar em incerteza baixa. A conclusão exige regressões dos
achados, matriz de omissões e integração PostgreSQL/AppTest isolada. Evidência
executada: 96 testes aprovados, zero ignorados, em
`docs/auditoria-2026-11-09/f07-integracao-v2.txt`; nove testes direcionados com
360 combinações de omissões. Entrega: `implement/reports/f07-correcao-ca009-v2.md`.
Homologação física no navegador e modelo treinado continuam fora deste aceite.

| ID | Tarefa | Responsável | Dependência | Arquivos Esperados | Evidência de Conclusão |
|---|---|---|---|---|---|
| **T07-01** | **Parcial — RF treinada em experimento sintético (DEC-026)**; modelo operacional pendente | Simulação e Análise | `F01`, `contracts/` | `src/analysis/priority_dataset.py`, `src/analysis/priority_experiment.py` | 936 linhas sintéticas; 585 treino, 117 teste temporal e 234 excluídas; exportação JSON e baseline. PND-011 operacional permanece aberta; não é modelo validado para concessionária |
| **T07-02** | **Corrigida no recorte heurístico v2 (DEC-025)** — `prioritize`/`evaluate` com imputação superior e ajuste de incerteza cadastral | Simulação e Análise | T07-01 | `src/services/priority_service.py` | Fator ausente recebe 1,0 + ajuste aditivo; inspeção/manutenção isolada não comprova zero falhas; qualidade completa usa `completo`; não é propensão calibrada |
| **T07-03** | **Concluída (heurística)** — explicabilidade por fatores presentes e ausentes | Simulação e Análise | T07-02 | `src/services/priority_service.py` | `AvaliacaoPrioridade` com `FatorPrioridade` (valor normalizado, peso, contribuição), `fatores_ausentes`, `ajuste_incerteza`, recomendação e `incerteza_cadastral` (DEC-014) |
| **T07-04** | **Concluída** — componente `MaintenancePrioritizer` na Tela 1 | Interface | T07-03, DEC-005 | `src/ui/maintenance_prioritizer.py` | Tabela ordenável com índice, categoria, selo “Incerteza Elevada — Cadastro Incompleto”, fatores ausentes, filtro e detalhamento; “Ver trecho no mapa” (AppTest `test_ranking_preventivo_f07_na_tela1_sem_rebaixar_incompletos`) |
| **T07-05** | **Concluída** — camada de prioridade preventiva no mapa | Interface | T07-04, T02-04 | `src/ui/schematic_map.py` | Toggle na Tela 1: cores por categoria, tracejado para incerteza elevada, seleção dourada preservada |
| **T07-06** | **Parcial** — inspeção de pesos e contribuições | Interface | T07-04 | `src/ui/maintenance_prioritizer.py` | Tabela de fatores com peso/contribuição por trecho; sem simulação de sensibilidade interativa |
| **T07-07** | **Reaberta e reverificada no recorte v2** — validar critério canônico **CA-009** | Validação | T07-02 | `tests/test_priority_incomplete.py`, `tests/test_mock_integration.py` | T-015 e 360 combinações adversariais preservam índice/categoria por omissão; inconclusivo não vira zero falhas; UI mostra v2/explicação e preserva banco; 96 testes PostgreSQL/AppTest aprovados, sem ignorados |
| **T07-08** | **Parcial — validação temporal sintética e explicabilidade executadas**; validação operacional pendente | Validação | T07-01, T07-03 | `tests/test_priority_training.py` | 11 testes: bloqueio de dados inelegíveis, split sem desfecho futuro, preprocessamento só no treino, equivalência RF/JSON, hashes e guardrail de ausências; limites em `implement/reports/f07-modelo-sintetico.md` |

Checkpoint de integração experimental: painel identificado na Tela 1 acompanha
trecho/amostra e preserva o ranking v2. Artefato inválido degrada apenas esse
painel. Suíte completa com PostgreSQL real descartável e AppTest: **108 OK,
zero ignorados**, `implement/reports/f07-modelo-integracao-final.txt`.

Atualização 2026-11-08 (branch `feature/f07-priorizacao-preventiva`, DEC-025): ranking
preventivo por **heurística transparente** (pesos declarados), não pelo modelo
treinado da DEC-008 — que permanece pendente (T07-01/T07-08, PND-011).
