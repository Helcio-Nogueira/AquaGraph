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

## Revisão de 2026-11-09 (DEC-027) — estado vigente

- **T07-01/T07-08:** retreino exato reproduz árvore/métricas; candidata balanceada
  escolhida em validação foi rejeitada por perder top-30 nos testes de 2023/2024.
  Modelo v1 preservado, corte de validação 0,25: TP/FN/FP 25/9/41 versus 5/29/1.
  Nenhuma melhora de ranking alegada. Artefatos `review-v2`; original intacto.
- **T07-04/T07-05:** fila RF experimental por capacidade K, botão de seleção
  sincronizada no mapa e ficha; pressão usada pela RF é média da janela liberada,
  distinta da leitura instantânea. Fila heurística v2 continua independente.
- **T07-07:** proteção por ausência mantém atenção 1,0 e é reportada separada
  do escore/corte; avaliar top-K bruto e protegido, sem vender incompletude como risco.
- **Dados/PND-011:** ampliado catálogo de estresse EPANET, 13 cenários e 9
  perturbações de vazamento, 111.033 observações correlacionadas. Não são novos
  rótulos anuais nem validação operacional. Próxima tarefa é base anual coerente
  com cobertura e features hidráulicas disponíveis na origem, não mais tuning
  dos 34 positivos divulgados. **118 testes completos passaram**, sem ignorados;
  evidência e limitações em `implement/reports/f07-revisao-preditiva.md`.

Atualização 2026-11-10 (branch `feature/ui-explicacoes-visual`): a avaliação agendada
(DEC-029, provisória) grava as 5 primeiras da heurística v2 e da fila RF em cada amostra
avaliada, em listas separadas do nível de ocorrência; explicações e revisão visual na Tela 1
(spec §11). Estados das tarefas abaixo inalterados.

Atualização 2026-11-08 (branch `feature/f07-priorizacao-preventiva`, DEC-025): ranking
preventivo por **heurística transparente** (pesos declarados), não pelo modelo
treinado da DEC-008 — que permanece pendente (T07-01/T07-08, PND-011).
