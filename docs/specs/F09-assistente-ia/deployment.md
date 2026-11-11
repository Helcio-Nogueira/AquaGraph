# F09 — Integração do Assistente na Implantação Híbrida

O Web App e os motores permanecem no servidor externo. O servidor consulta o Ollama/Nemotron no notebook somente por Tailscale. O modelo não recebe acesso a SQL, shell ou Python arbitrários.

Fluxo:

1. Web App recebe solicitação.
2. Servidor envia contexto mínimo ao endpoint privado.
3. Nemotron responde ou solicita ferramenta.
4. Servidor valida allowlist, argumentos, permissões e limites.
5. Ferramenta consulta o banco ou registra tarefa persistente.
6. Resultado retorna ao assistente, quando disponível.

Timeout, concorrência, autenticação, autorização e disponibilidade devem ser configuráveis. A falha do notebook não interrompe consultas convencionais, simulações ou resultados já persistidos.

> **Nota (2026-11-10, DEC-032 provisória):** o serviço implementado usa, por padrão, a Groq pela internet (`AQUAGRAPH_LLM_URL`, chave em `AQUAGRAPH_LLM_API_KEY` no ambiente ou no `.env` da raiz, fora do Git). O caminho Ollama por Tailscale desta página continua disponível por configuração. Timeout configurável (`AQUAGRAPH_LLM_TIMEOUT_S`, padrão 20 s); autenticação do Ollama, concorrência e implantação externa seguem pendentes (PND-014, PND-028).
