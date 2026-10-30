# AquaGraph — Auditoria do Estado do Projeto

| Campo | Valor |
|---|---|
| Data da auditoria | 2026-10-30 |
| Escopo | Documentação SDD, contratos, mocks, código, testes e rede experimental |
| Método | Inspeção de arquivos rastreados, busca de referências e `git status` |

## 1. Resultado executivo

O repositório possui uma estrutura SDD extensa, contratos documentados e especificações F01–F09. A auditoria não encontrou diretórios `src/` ou `tests/` rastreados, arquivos concretos em `mocks/` nem um `.inp` da Net3. Assim, não há evidência de implementação executável, integração funcional, modelo treinado ou teste de aceite executado.

Também não há evidência de VPS, Docker Compose, PostgreSQL operacional, Tailscale, Caddy, APScheduler, worker ou backup executado. A implantação híbrida está documentada como planejamento em [docs/implantacao.md](implantacao.md), não como ambiente disponível.

As decisões aprovadas permanecem preservadas:

- Streamlit em [DEC-005](decisoes.md);
- F07 com Random Forest/análise de sobrevivência, horizonte de 12 meses e validação temporal em [DEC-008](decisoes.md);
- Ollama/Nemotron 3 Nano 4B em [DEC-010](decisoes.md);
- cinco papéis em [`agents/README.md`](../agents/README.md).

## 2. Classificação por domínio

| Domínio | Classificação | Evidência | Limitação |
|---|---|---|---|
| Governança SDD | Apenas documentado | `AGENTS.md`, `agents/README.md`, `docs/architecture/SDD.md` | Não há implementação para verificar integração |
| Contratos de dados | Apenas documentado | `contracts/README.md` descreve 13 entidades | Não há schemas executáveis ou validadores rastreados |
| Mocks Alpha/Beta | Planejado; ausente | `mocks/README.md` especifica arquivos previstos | Diretório não contém datasets concretos |
| F01–F08 | Especificado; implementação ausente | Pastas `docs/specs/F01` a `F08` | Não há `src/` nem `tests/` |
| F07 | Decisão aceita; implementação ausente | `DEC-008`, `docs/specs/F07-*` | Não há base temporal ou modelo treinado |
| F09 | Especificado para incremento futuro | `docs/specs/F09-*`, `DEC-010` e `DEC-011` | Ollama e ferramentas não verificadas no repositório |
| F10 detecção/localização | Especificado nesta consolidação | `docs/specs/F10-deteccao-localizacao` | Sem dados, código ou métricas executadas |
| Net3/EPANET | Pendente/bloqueado | Não há `.inp` rastreado | Não é possível registrar contagens, hash ou executar cenário |
| Validação | Critérios documentados; não verificada | `docs/validacao.md` | Não há diretório `tests/` |

## 3. Evidências executadas

- `git ls-files` sem diretórios `src/` ou `tests/` e sem arquivo `.inp`.
- `git status --short` e `git diff --stat` para preservar alterações locais.
- Busca textual por Net3, F07, F09, ActiveSensing, Random Forest, Streamlit e Ollama.
- Inspeção de `README.md`, `contracts/README.md`, `mocks/README.md`, requisitos, decisões, roadmap e specs.
- Após a auditoria inicial, foi criado [`docs/coordenacao-agentes.md`](coordenacao-agentes.md)
  com a matriz operacional, backlog, isolamento e prompts da primeira tarefa.
- Foi criada a configuração curta [`/.github/copilot-instructions.md`](../.github/copilot-instructions.md),
  que referencia `AGENTS.md`; ela não despacha sessões nem configura o Codex.

## 4. Próximas tarefas executáveis

1. Criar os contratos executáveis e o primeiro lote de mocks F01.
2. Adicionar testes mínimos para validação de contratos e CA-005.
3. Obter e inspecionar o `.inp` Net3 antes de qualquer contagem ou execução.
4. Implementar a fatia vertical F01 → F02.
5. Implementar F10 com dados experimentais separados por evento.
6. Implementar F07 somente com dataset temporal elegível e sem declarar calibração real.
7. Implementar a allowlist de ferramentas F09 após os serviços centrais existirem.
