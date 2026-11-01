# AquaGraph — Auditoria do Estado do Projeto

| Campo | Valor |
|---|---|
| Data da auditoria | Atualização documental desta revisão |
| Escopo | Documentação SDD, contratos, mocks, código, testes e rede experimental |
| Método | Inspeção de arquivos rastreados, busca de referências e `git status` |

## 1. Resultado executivo

O repositório possui uma estrutura SDD extensa, contratos documentados e
implementação parcial de modelos de domínio e `DataStore` em
`implement/src/`. Não há arquivo `.inp` Net3, séries hidráulicas preparadas,
scripts de importação/reprodução ou implementação das duas telas rastreados.
Assim, não há evidência de importação Net3, reprodução temporal, integração
funcional, modelo treinado ou teste de aceite operacional executado.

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
| Mocks complementares | Planejado; parcialmente ausente | `mocks/README.md` e fixtures GIS existentes | SCADA, manutenção e hidráulica ainda não estão completos |
| F01–F08 | Especificado; implementação parcial | `implement/src/domain` e `implement/src/persistence` | Adaptadores, telas e serviços permanecem ausentes |
| F07 | Decisão aceita; implementação ausente | `DEC-008`, `docs/specs/F07-*` | Não há base temporal ou modelo treinado |
| F09 | Especificado para incremento futuro | `docs/specs/F09-*`, `DEC-010` e `DEC-011` | Ollama e ferramentas não verificadas no repositório |
| F10 detecção/localização | Especificado nesta consolidação | `docs/specs/F10-deteccao-localizacao` | Sem dados, código ou métricas executadas |
| Net3/EPANET | Pendente/bloqueado | Não há `.inp` rastreado; `import wntr` falhou no ambiente auditado | Não é possível registrar hash, executar cenário ou preparar séries |
| Validação | Critérios documentados; não verificada | `docs/validacao.md` | Não há diretório `tests/` |

## 3. Evidências executadas

- `git ls-files` lista apenas `implement/src/` e `implement/tests/` para código/testes; não há `.inp`, séries ou scripts Net3.
- `python -c "import wntr; print(wntr.__version__)"` falhou com `ModuleNotFoundError: No module named 'wntr'`; nenhuma instalação foi feita nesta tarefa.
- `git status --short` e `git diff --stat` para preservar alterações locais.
- Busca textual por Net3, F07, F09, ActiveSensing, Random Forest, Streamlit e Ollama.
- Inspeção de `README.md`, `contracts/README.md`, `mocks/README.md`, requisitos, decisões, roadmap e specs.
- Após a auditoria inicial, foi criado [`docs/coordenacao-agentes.md`](coordenacao-agentes.md)
  com a matriz operacional, backlog, isolamento e prompts da primeira tarefa.
- Foi criada a configuração curta [`/.github/copilot-instructions.md`](../.github/copilot-instructions.md),
  que referencia `AGENTS.md`; ela não despacha sessões nem configura o Codex.

## 4. Próximas tarefas executáveis

1. Obter e inspecionar o `.inp` Net3 conforme o procedimento em `docs/implantacao.md`.
2. Fixar WNTR compatível, registrar manifesto e preparar uma série EPS com estados diferentes.
3. Definir o esquema PostgreSQL para referência completa, amostras liberadas e cursor de reprodução.
4. Criar os contratos executáveis e os mocks complementares F01.
5. Implementar o worker/agendador da Tela 1 com idempotência e sem acesso futuro.
6. Implementar a Tela 2 e o isolamento de snapshots/cenários.
7. Implementar F07 apenas com dataset elegível; mocks não comprovam calibração.
8. Implementar a allowlist de ferramentas F09 após os serviços centrais existirem.
