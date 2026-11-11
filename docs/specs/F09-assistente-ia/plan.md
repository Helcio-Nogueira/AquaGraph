# Plano de Implementação: F09 — Assistente de IA Contextual (LLM Local)

| Campo | Valor |
|---|---|
| **Feature** | F09 |
| **Componentes Afetados** | `AssistantService`, `ToolRegistry`, `LocalLLMClient`, `ChatPanel` (UI) |
| **Status** | Aprovado (Planejado para Etapa B / C — Pós-MVP) |

---

## 1. Contratos e Interfaces de Software

### Cliente de LLM Local Desacoplado
```python
from abc import ABC, abstractmethod
from typing import Dict, Any, List

class LocalLLMClient(ABC):
    @abstractmethod
    def generate_response(self, prompt: str, tools: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Comunica-se com o runtime local de inferência (Ollama / vLLM / llama.cpp)."""
        pass
```

### Serviço de Orquestração do Assistente
```python
class AssistantService:
    def __init__(self, llm_client: LocalLLMClient, tool_registry: Any):
        self.llm_client = llm_client
        self.tool_registry = tool_registry

    def process_query(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Executa o ciclo: recupera contexto -> chama ferramentas -> formata resposta."""
        ...
```

---

## 2. Dependências e Runtime Homologado
- `F01` a `F08`: Modelos de domínio e serviços de aplicação operacionais.
- **Runtime Local:** Ollama (executando localmente em `http://localhost:11434`).
- **Modelo Homologado:** `nemotron-3-nano:4b` (~2,8–2,9 GB download), aprovado na **DEC-010**.
- **Hardware Alvo:** Execução local suportada em CPU/GPU integrada com footprint $\le 3.5$ GB VRAM/RAM.

---

> **Nota (2026-11-10, DEC-032 provisória):** por decisão do usuário, o provedor padrão do assistente é a Groq (API compatível com OpenAI, `openai/gpt-oss-120b`), com o Ollama/Nemotron desta seção atrás de `AQUAGRAPH_LLM_PROVIDER=ollama` e o modo roteirizado como degradação. A interface `LocalLLMClient` recebe mensagens de chat e ferramentas no formato OpenAI (`generate_response(messages, tools)`) em vez de um prompt único. Ratificação pendente (PND-026); dados reais exigem a PND-028.

## 3. Validação
- Teste com mock de LLM local offline (**CA-011**).
- Teste de recusa de cálculo hidráulico textual (**CA-012**).
- Teste de neutralização de prompt injection em notas de campo (**CA-013**).

