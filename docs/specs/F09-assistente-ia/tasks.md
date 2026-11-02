# Tarefas: F09 — Assistente de IA Contextual (LLM Local)

> **Caminhos relativos a `implement/` (DEC-024).** `src/…` = `implement/src/…` e `tests/…` = `implement/tests/…`; os componentes de UI citados como `src/ui/<componente>.*` ficam em `implement/src/ui/components/<componente>.py`; `contracts/` e `mocks/` continuam na raiz do repositório (`docs/plano/02-arquitetura.md` §2.2.6).

| ID | Tarefa | Responsável | Dependência | Arquivos Esperados | Evidência de Conclusão |
|---|---|---|---|---|---|
| **T09-01** | Definir interface `LocalLLMClient` e `ToolRegistry` de consulta à rede | Simulação e Análise | `contracts/` | `src/assistant/llm_client.py` | Classes com tipagem estrita e catálogo de ferramentas |
| **T09-02** | Implementar prompt de sistema e regras de recusa de cálculo hidráulico (**CA-012**) | Simulação e Análise | T09-01 | `src/assistant/prompts.py` | Teste validando recusa em estimar pressões por texto |
| **T09-03** | Implementar sanitização e isolamento de dados de campo contra prompt injection (**CA-013**) | Simulação e Análise | T09-01 | `src/assistant/sanitizer.py` | Teste submetendo texto malicioso sem fuga de contexto |
| **T09-04** | Implementar tratamento de falha segura e degradação graciosa (**CA-011**) | Interface / Simulação | T09-01 | `src/assistant/service.py` | Teste com backend offline operando sem travar |
| **T09-05** | Construir componente `ChatPanel` integrado contextualmente às Telas 1 e 2 | Interface | T09-04, DEC-005 | `src/ui/chat_panel.py` | Interface modal/lateral expansível de conversação |
| **T09-06** | Teste de integração ponta a ponta do Assistente de IA | Validação | T09-04, T09-05 | `tests/test_assistant_integration.py` | Suíte completa cobrindo CA-011, CA-012 e CA-013 |

