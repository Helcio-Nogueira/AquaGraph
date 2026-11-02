# Tarefas: F07 — Priorizar Inspeções e Manutenção

> **Caminhos relativos a `implement/` (DEC-024).** `src/…` = `implement/src/…` e `tests/…` = `implement/tests/…`; os componentes de UI citados como `src/ui/<componente>.*` ficam em `implement/src/ui/components/<componente>.py`; `contracts/` e `mocks/` continuam na raiz do repositório (`docs/plano/02-arquitetura.md` §2.2.6).

| ID | Tarefa | Responsável | Dependência | Arquivos Esperados | Evidência de Conclusão |
|---|---|---|---|---|---|
| **T07-01** | Implementar `PredictiveFailureModel` (Random Forest / Sobrevivência com horizonte de 12 meses) | Simulação e Análise | `F01`, `contracts/` | `src/analysis/predictive_models.py` | Pipeline de features e inferência preditiva estruturado |
| **T07-02** | Implementar `PriorityCalculationService` com propensão de 12 meses e ajuste de incerteza cadastral | Simulação e Análise | T07-01 | `src/services/priority_service.py` | Trechos incompletos recebem alerta sem redução artificial de atenção |
| **T07-03** | Estruturar explicabilidade do modelo (Feature Importances / fatores presentes e ausentes) | Simulação e Análise | T07-02 | `src/services/priority_service.py` | Objeto `AvaliacaoPrioridade` populado com explicabilidade |
| **T07-04** | Construir componente `MaintenancePrioritizer` na Tela 1 (Streamlit) | Interface | T07-03, DEC-005 | `src/ui/maintenance_prioritizer.py` | Tabela com filtros, ordenação e badges de incerteza |
| **T07-05** | Integrar camada de prioridade preventiva no `MapViewer` | Interface | T07-04, T02-04 | `src/ui/map_viewer.py` | Tubulações coloridas pela faixa de prioridade preventiva |
| **T07-06** | Adicionar painel de inspeção de sensibilidade e importância de variáveis | Interface | T07-04 | `src/ui/priority_config.py` | Visualização interativa da contribuição de cada feature |
| **T07-07** | Validar critério canônico **CA-009** (evidências insuficientes) | Validação | T07-02 | `tests/test_priority_incomplete.py` | Suíte de testes verificando não-rebaixamento por omissão |
| **T07-08** | Testar divisão temporal e explicabilidade de posições do ranking | Validação | T07-01, T07-03 | `tests/test_priority_explain.py` | Teste garantindo ausência de data leakage temporal |
