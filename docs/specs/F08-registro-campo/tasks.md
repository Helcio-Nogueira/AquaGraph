# Tarefas: F08 — Registrar Resultados de Campo

> **Caminhos relativos a `implement/` (DEC-024).** `src/…` = `implement/src/…` e `tests/…` = `implement/tests/…`; os componentes de UI citados como `src/ui/<componente>.*` ficam em `implement/src/ui/components/<componente>.py`; `contracts/` e `mocks/` continuam na raiz do repositório (`docs/plano/02-arquitetura.md` §2.2.6).

| ID | Tarefa | Responsável | Dependência | Arquivos Esperados | Evidência de Conclusão |
|---|---|---|---|---|---|
| **T08-01** | Implementar `FieldResultService` para persistência de laudos e intervenções | Dados e Integração | `F01`, `contracts/` | `src/services/field_result_service.py` | Métodos de gravação com validação de campos |
| **T08-02** | Implementar máquina de transição de status de ocorrências | Dados e Integração | T08-01, `F04` | `src/services/field_result_service.py` | Transições de status testadas com matriz completa |
| **T08-03** | Implementar atualização automática do histórico cadastral do trecho | Dados e Integração | T08-01 | `src/services/field_result_service.py` | Inspeção e reparo refletidos no `PipeDetail` |
| **T08-04** | Construir componente `InspectionRecorder` na Tela 1 | Interface | T08-01, DEC-005 | `src/ui/inspection_recorder.py` | Formulário modal com validação e feedback |
| **T08-05** | Desenvolver gerador de recomendações de método alternativo | Simulação e Análise | T08-01 | `src/services/inspection_suggestion.py` | Retorno de sugestão após resultado inconclusivo |
| **T08-06** | Validar critério canônico **CA-010** (inspeção inconclusiva) | Validação | T08-02, T08-05 | `tests/test_inspection_inconclusive.py` | Teste confirmando permanência em investigação |
| **T08-07** | Teste de integração do ciclo completo Detecta $\to$ Aprende | Validação | T08-02, `F04` | `tests/test_full_cycle.py` | Suíte E2E cobrindo da anomalia ao laudo final |

