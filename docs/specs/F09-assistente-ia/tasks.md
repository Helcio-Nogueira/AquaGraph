# Tarefas: F09 — Assistente de IA Contextual (LLM Local)

| ID | Tarefa | Responsável | Dependência | Arquivos Esperados | Evidência de Conclusão |
|---|---|---|---|---|---|
| **T09-01** | Definir interface `LocalLLMClient` e `ToolRegistry` de consulta à rede | Simulação e Análise | `contracts/` | `src/assistant/llm_client.py` | Classes com tipagem estrita e catálogo de ferramentas |
| **T09-02** | Implementar prompt de sistema e regras de recusa de cálculo hidráulico (**CA-012**) | Simulação e Análise | T09-01 | `src/assistant/prompts.py` | Teste validando recusa em estimar pressões por texto |
| **T09-03** | Implementar sanitização e isolamento de dados de campo contra prompt injection (**CA-013**) | Simulação e Análise | T09-01 | `src/assistant/sanitizer.py` | Teste submetendo texto malicioso sem fuga de contexto |
| **T09-04** | Implementar tratamento de falha segura e degradação graciosa (**CA-011**) | Interface / Simulação | T09-01 | `src/assistant/service.py` | Teste com backend offline operando sem travar |
| **T09-05** | Construir componente `ChatPanel` integrado contextualmente às Telas 1 e 2 | Interface | T09-04, DEC-005 | `src/ui/chat_panel.py` | Interface modal/lateral expansível de conversação |
| **T09-06** | Teste de integração ponta a ponta do Assistente de IA | Validação | T09-04, T09-05 | `tests/test_assistant_integration.py` | Suíte completa cobrindo CA-011, CA-012 e CA-013 |

## Estado de implementação (2026-11-10)

Serviço na branch `feature/f09-assistente-ia` (base `feature/ui-paleta` @e4c97ae); a interface (T09-05) é feita em paralelo na branch `feature/f09-assistente-ui`. Provedor padrão Groq por decisão do usuário (DEC-032, provisória; PND-026 a PND-029). Os arquivos ficam em `implement/src/assistant/`; o `llm_client.py` previsto em T09-01 foi dividido em `config.py`, `llm_client.py` e `tools.py`.

| ID | Estado | Evidência |
|---|---|---|
| **T09-01** | Concluída no recorte do serviço | `LocalLLMClient` (ABC) com `OpenAICompatibleClient`/`GroqClient`, `OllamaClient` e `ScriptedClient`; `ToolRegistry` com 11 ferramentas em allowlist, JSON Schema, ids validados contra o objeto de leitura e limite de chamadas. `test_assistant_tools.py`, `test_assistant_config.py`, `GroqRecordedTest` e `OllamaRecordedTest` |
| **T09-02** | Concluída no recorte do serviço | `prompts.py`: regras invioláveis, recusa padrão e `guard` que barra número de pressão/vazão futura na resposta do modelo; rascunho de cenário oferecido. `Ca012RefusalTest` (6 testes) |
| **T09-03** | Concluída no recorte do serviço | `sanitizer.py`: `<dados>` com escape; ferramentas de interface só com pedido do operador; texto do modelo descartado se ele tentar agir sem pedido. `Ca013InjectionTest` e `SanitizerTest` |
| **T09-04** | Concluída no recorte do serviço | `service.py`: `process_query` nunca levanta exceção; porta fechada real, sem chave, desligado, tempo, HTTP 401/429/500 e JSON inválido caem no roteirizado. `Ca011DegradationTest` (6 testes) |
| **T09-05** | Em andamento em outra branch | `feature/f09-assistente-ui` |
| **T09-06** | Parcial | 57 testes unitários do serviço (`implement/reports/f09-assistente-ia-servico-tests.log`); falta a integração ponta a ponta com a interface (AppTest) e a suíte completa após a junção das branches |
