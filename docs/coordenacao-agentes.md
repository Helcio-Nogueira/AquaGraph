# Coordenação de agentes e execução incremental

| Campo | Valor |
|---|---|
| Projeto | AquaGraph |
| Método | SDD — Spec-Driven Development |
| Estado | Guia operacional; nenhuma sessão externa foi iniciada |
| Fonte normativa | [`AGENTS.md`](../AGENTS.md) e decisões em [`docs/decisoes.md`](decisoes.md) |

Este documento organiza a execução entre Copilot e Codex. Ele não cria um
sexto papel permanente, não altera contratos e não significa que uma tarefa foi
iniciada apenas porque existe uma especificação ou um prompt.

## 1. Diagnóstico auditado

### Evidências observadas

> Estado verificado em 2026-10-31. As referências à auditoria inicial abaixo
> são históricas e não substituem a verificação do estado atual.

- Os cinco papéis estão documentados em [`agents/README.md`](../agents/README.md).
- As regras gerais estão em [`AGENTS.md`](../AGENTS.md).
- A implementação rastreada está sob `implement/src/` e os testes sob
  `implement/tests/`; não há `src/` ou `tests/` na raiz. A auditoria inicial em
  [`docs/auditoria.md`](auditoria.md) registrou corretamente a ausência desses
  diretórios na época, antes da implementação de T01-01 e T01-09.
- `mocks/` contém a especificação, mas não os arquivos demonstrativos
  concretos previstos.
- Não há arquivo Net3 `.inp`, implantação executável, banco PostgreSQL,
  worker, Docker Compose, Tailscale, Caddy ou Ollama verificável no repositório.
- A configuração rastreada em `.github/copilot-instructions.md` referencia
  [`AGENTS.md`](../AGENTS.md), mas não despacha sessões nem configura o Codex.
  As tarefas devem solicitar explicitamente a leitura de [`AGENTS.md`](../AGENTS.md)
  e dos arquivos listados no pacote de tarefa.

### Classificação

| Área | Estado | Consequência |
|---|---|---|
| Governança | Documentada | Pode orientar tarefas, mas não despacha sessões automaticamente |
| Contratos | Documentados | Precisam virar modelos/testes executáveis antes dos adaptadores |
| F01 | T01-01 e T01-09 implementadas | Adaptadores e integração permanecem pendentes |
| F02–F10 | Especificadas ou planejadas | Dependem de entregas anteriores e/ou dados ausentes |
| Net3 e implantação | Bloqueadas para execução real | Não declarar evidência operacional sem arquivos e ambiente |

## 2. Papel, ferramenta, instância e tarefa

- **Papel:** fronteira de responsabilidade documentada; um papel não equivale
  a uma sessão.
- **Ferramenta:** Copilot no VS Code ou Codex no terminal. Nenhuma ferramenta
  é presumida superior sem evidência da tarefa.
- **Instância:** uma sessão concreta, com diretório, branch, contexto e
  escopo próprios.
- **Tarefa:** entrega delimitada, com entradas, saídas, critérios de aceite e
  condição de parada.

O Copilot atual pode exercer a coordenação. Copilot ou Codex podem executar
uma tarefa implementadora. A instância deve encerrar a tarefa antes de assumir
outra, salvo decisão explícita da coordenação.

## 3. Matriz operacional dos cinco papéis

| Papel | Responsabilidade e limites | Tarefas elegíveis agora | Arquivos principais | Dependências e revisão |
|---|---|---|---|---|
| 1. Especificação e Produto | Requisitos, decisões, critérios e backlog; não implementa código nem testes de produção | Refinar tarefa e registrar bloqueios; não há mudança de produto pendente nesta rodada | `docs/produto.md`, `docs/decisoes.md`, `docs/specs/**`, `docs/roadmap.md`, `docs/pendencias.md` | PO para decisões substanciais; revisão de qualquer alteração de contrato |
| 2. Dados e Integração | Modelos, contratos executáveis, adaptadores, normalização e mocks; não implementa UI ou motores | Adaptadores e mocks de F01, após leitura dos contratos | `contracts/**`, `mocks/**`, `implement/src/domain/**`, `implement/src/adapters/**` | Contratos estáveis; revisão de integração e proveniência |
| 3. Interface | Apresentação, telas, mapas e interações; não calcula risco ou hidráulica | Aguardar adaptadores e serviços de F01/F02 | `implement/src/ui/**`, `implement/src/components/**` | Contratos de dados; revisão visual e de desacoplamento |
| 4. Simulação e Análise | WNTR/EPANET, análise, F07 e backend F09; não recebe regras da UI ou do LLM | Aguardar modelos, adaptadores e dados; Net3 permanece bloqueada | `implement/src/simulation/**`, `implement/src/analysis/**`, `implement/src/assistant/**` | Contratos do Papel 2 e specs; revisão de leakage, idempotência e análise |
| 5. Validação | Testes, critérios de aceite e evidências; não altera código para fazer teste passar | Validar T01-01/T01-09 e preparar testes dos próximos adaptadores | `implement/tests/**`, `docs/validacao.md`, `docs/testing.md` | Entregáveis dos demais papéis; revisão independente de mudanças críticas |

O Papel 5 pode criar testes da tarefa atribuída em conjunto com a entrega,
quando isso estiver explicitamente autorizado no pacote. A propriedade de
`implement/tests/**` não autoriza alterar a implementação para corrigir falhas.

## 4. Propriedade e isolamento

### Arquivos sensíveis

Contratos, modelos de domínio, migrações, dependências, Compose, configuração
central e instruções globais têm um único responsável por período. Mudança fora
do escopo deve ser registrada para a coordenação; não deve ser feita
silenciosamente.

### Worktrees e recursos

Usar uma branch por tarefa implementadora e um worktree separado quando o
estado do repositório permitir. O estado inicial deve ser verificado no momento
da abertura da tarefa; alterações locais não relacionadas devem ser preservadas
e não podem ser descartadas pelo agente. A documentação pode ser alterada na
branch de trabalho somente quando fizer parte explícita do escopo da tarefa.

Worktrees não isolam banco, portas, diretórios de saída, ambientes Python ou
volumes Docker. Cada tarefa que usar esses recursos deve declarar nomes e
diretórios próprios. Testes não podem apontar para o banco usado pelos
avaliadores, nem executar migrações destrutivas.

### Ordem de integração

1. Modelo/contrato executável.
2. Adaptadores e mocks derivados do contrato.
3. Serviços que consomem os adaptadores.
4. Interface e análise que consomem serviços estáveis.
5. Testes de integração e revisão do diff integrado.

Somente a coordenação atualiza a branch compartilhada de integração.

## 5. Controle de consumo

### Limite inicial

- Uma instância coordenadora.
- Até duas instâncias implementadoras simultâneas.
- Nenhuma sessão adicional é aberta automaticamente.

O limite é teto, não meta. O modo econômico usa uma implementadora por vez,
coordenação apenas na distribuição/bloqueio/integração e revisão independente
somente para mudanças críticas.

Classificação relativa:

| Consumo | Exemplos | Controle |
|---|---|---|
| Baixo | leitura de contrato, teste direcionado, documentação pontual | uma sessão curta e escopo fechado |
| Médio | modelo de domínio, adaptador, migração | contexto mínimo e testes focados |
| Alto | F07, WNTR, worker persistente, integração de implantação | uma tarefa por sessão, revisão e critérios explícitos |

Não estimar tokens sem métricas. Registrar apenas sinais observáveis: duração,
releituras, tentativas, bloqueios e comandos executados. Não repetir auditorias
completas nem usar várias sessões para escolher entre implementações sem
experimento autorizado.

## 6. Backlog priorizado e estado

| Ordem | ID | Entrega | Dependências | Estado |
|---:|---|---|---|---|
| 1 | T01-01 | Dataclasses do modelo de domínio | `contracts/README.md` | **Concluída** |
| 2 | T01-09 | `DataStore` in-memory | T01-01 | **Concluída** |
| 3 | T01-02 a T01-05 | Adaptadores GIS, SCADA, manutenção e hidráulico | T01-01 e mocks concretos | Bloqueadas por mocks concretos |
| 4 | T01-06 a T01-08 | Integração, conflitos e normalização | T01-02 a T01-05 | Bloqueadas |
| 5 | T01-10 | Integração completa | T01-06 a T01-09 | Bloqueada |
| 6 | F02/F03 | Consulta e inspeção | F01 | Bloqueadas |
| 7 | F07 | Priorização preditiva de 12 meses | base temporal elegível e F01 | Bloqueada por PND-011 |
| 8 | F10 | Detecção/localização experimental | dados e contratos de medição | Bloqueada por dados |
| 9 | implantação | PostgreSQL, worker, agendador e backups | decisão de provedor/RPO-RTO | Bloqueada por PND-012–014 |

### Estado da primeira rodada

T01-01 e T01-09 foram implementadas em `implement/` e devem ser tratadas como
entregas concluídas, sujeitas à revisão e à integração. A próxima rodada deve
priorizar os mocks concretos e os adaptadores T01-02 a T01-05; não declarar
esses adaptadores prontos enquanto os arquivos de entrada previstos não
existirem. Abrir duas implementadoras agora aumentaria conflito e releitura,
sem ganho comprovado.

## 7. Pacote e prompt da T01-01

### Pacote

- **Papel:** 2 — Dados e Integração.
- **Ferramenta sugerida:** Copilot ou Codex, conforme disponibilidade.
- **Branch/worktree:** branch própria criada a partir da branch de integração;
  não editar o diretório compartilhado. O pacote está concluído e serve apenas
  como registro histórico da tarefa.
- **Leitura obrigatória:** `AGENTS.md`, `contracts/README.md`,
  `docs/specs/F01-integracao-dados/spec.md`,
  `docs/specs/F01-integracao-dados/plan.md` e este documento.
- **Alteração permitida:** `implement/src/domain/models.py` e diretórios mínimos
  necessários para `implement/src/domain`; não alterar contratos, UI, análise,
  testes de outros agentes ou dependências.
- **Critérios:** dataclasses tipadas para as entidades requeridas em F01,
  campos/unidades/invariantes coerentes com o contrato, importação compilável,
  sem preenchimento silencioso de desconhecidos.
- **Verificação:** compilação/importação e teste direcionado, se o ambiente
  já permitir; relatar verificações não executadas.
- **Parada:** parar e registrar bloqueio se o contrato exigir decisão nova,
  dependência não disponível ou mudança fora dos arquivos permitidos.

### Prompt pronto

> Registro histórico — não executar novamente. T01-01 da F01 foi concluída em
> `implement/src/domain/models.py`. Antes de qualquer tarefa subsequente, leia
> `AGENTS.md`, `contracts/README.md`, `docs/specs/F01-integracao-dados/spec.md`,
> `docs/specs/F01-integracao-dados/plan.md` e
> `docs/coordenacao-agentes.md`. Trabalhe em branch/worktree próprio.
> Implemente apenas as dataclasses do modelo de domínio em
> `implement/src/domain/models.py`, respeitando tipos, unidades, campos obrigatórios,
> nulabilidade, proveniência e qualidade cadastral documentados. Não invente
> campos, não altere contratos, UI, adaptadores, análise, dependências ou
> migrações. Preserve desconhecidos como `None` quando o contrato permitir.
> Execute somente verificações proporcionais e informe arquivos, testes,
> limitações, bloqueios e qualquer impacto de contrato. Se faltar uma decisão
> de produto, pare e registre o bloqueio em vez de improvisar.

## 8. Ciclo de comunicação e integração

Cada relatório deve conter: ID, papel, branch/worktree, arquivos alterados,
comportamento, testes e saída relevante, verificações não executadas,
limitações, pendências e impactos em contratos/migrações.

Estados permitidos: `Planejada`, `Pronta`, `Em execução`, `Bloqueada`, `Em
revisão`, `Integrada`. A coordenação mantém o registro central; sessões não
compartilham memória automaticamente.

Checklist de integração:

- [ ] Diff revisado contra o pacote e sem arquivos fora do escopo.
- [ ] Contratos e decisões não foram alterados silenciosamente.
- [ ] Testes direcionados executados, ou lacunas registradas.
- [ ] Estado de recursos externos e worktree verificado.
- [ ] Revisão independente feita quando o risco justificar.
- [ ] Entrega integrada na ordem de dependências.
- [ ] Auditoria/documentação atualizada sem declarar implementação ausente.

## 9. Análise crítica e riscos

| Tipo e prioridade | Evidência | Situação concreta | Impacto | Menor correção e verificação |
|---|---|---|---|---|
| **Inconsistência comprovada — alta** | `docs/specs/F01-integracao-dados/plan.md` descreve mocks disponíveis, mas [`docs/auditoria.md`](auditoria.md) registra que estão ausentes | T01-02 a T01-05 começam tentando abrir arquivos inexistentes | Retrabalho e falsos testes verdes | Corrigir o status para “planejado/ausente”; verificar com listagem de `mocks/` |
| **Risco plausível — alto** | PostgreSQL, worker, APScheduler e Compose estão planejados em [`docs/implantacao.md`](implantacao.md), sem código executável | Dois agentes alteram schema, worker e dependências no mesmo período | Conflitos e consumo alto | Um responsável por migrações/dependências; verificar diff integrado e migração em banco isolado |
| **Risco plausível — alto** | F07 exige base temporal, mas PND-011 está aberta | Um agente treina com mocks e apresenta probabilidade como calibrada | Leakage e conclusão metodologicamente inválida | Separar demonstração de evidência; verificar split temporal, rótulos e relatório de proveniência |
| **Risco plausível — médio** | Papel 3 apresenta F07 e Papel 4 calcula, com fronteira registrada em `agents/README.md` | Regra de risco é duplicada na UI | Divergência entre ranking e serviço | UI consumir somente contrato; teste comparando saída do serviço e apresentação |
| **Informação insuficiente — alta** | Não há `.inp` Net3 nem ambiente de servidor | Não é possível validar EPANET ou disponibilidade | Critérios operacionais permanecem não verificados | Obter arquivo/ambiente e registrar hash, capacidade e evidência antes de executar |
| **Risco plausível — médio** | Cinco papéis têm propriedade de arquivos, mas não havia registro operacional de instâncias | Duas sessões editam configuração ou documentação global | Conflito lógico mesmo em worktrees diferentes | Usar este guia e um único coordenador; verificar branch, escopo e relatório |
| **Risco plausível — médio** | F09, F10 e F07 tratam problemas analíticos diferentes | Assistente interpreta detecção como previsão preventiva | Comunicação operacional incorreta | Manter contratos separados e testar rótulo/origem/horizonte de cada resultado |

Antes do paralelismo, resolver apenas os bloqueios que afetam a tarefa:
contrato do modelo e propriedade de arquivos. Durante a implementação, tratar
testes de integração, dependências e isolamento de recursos. Deixar para
evolução futura a escala de múltiplos workers, alta disponibilidade e otimização
de tokens, pois não há evidência operacional que as justifique no MVP.

## 10. Pendências que exigem decisão do Product Owner

- PND-011: base temporal elegível e dependência concreta para F07.
- PND-012: provedor, domínio, orçamento e início da VPS.
- PND-013: RPO/RTO, retenção e destino dos backups.
- PND-014: capacidade real da VPS e endpoint Ollama.

Nenhuma dessas pendências deve ser resolvida por uma instância implementadora
por inferência silenciosa.

## 11. Git Workflow: responsabilidade do Codex na criação de branches por feature

Ao iniciar uma nova feature ou tarefa de implementação, o Codex deve verificar
o estado do Git e criar uma branch exclusiva antes de editar qualquer arquivo.
Se não tiver permissão ou informação suficiente para criar a branch, deve
solicitar a criação à coordenação e permanecer sem editar arquivos.

A branch deve seguir o padrão:

```text
feature/<id>-<descricao-curta>
```

Antes de criar a branch, o Codex deve:

- verificar o estado do Git;
- confirmar a branch-base indicada pela coordenação;
- preservar alterações locais não relacionadas;
- verificar se a branch já existe;
- evitar editar a branch compartilhada diretamente.

A branch-base padrão é a branch de integração indicada pela coordenação. Se a
coordenação não indicar uma branch-base, usar `main` somente após confirmar que
ela é a branch de integração atual; se houver dúvida, registrar o bloqueio.

A criação automática não autoriza operações destrutivas. O Codex não deve usar
git reset --hard, git checkout --, apagar branches ou descartar alterações
sem autorização explícita.

Depois de criar a branch, deve informar:

- nome da branch;
- branch-base;
- commit-base;
- diretório ou worktree utilizado;
- estado inicial do Git.

Cada feature deve possuir uma branch própria. O worktree é opcional e só deve
ser criado após verificar que as alterações locais, diretórios de saída,
ambientes e recursos compartilhados não serão afetados. A branch só poderá ser
integrada após implementação, testes, revisão do Copilot no VS Code e aprovação
registrada no relatório da tarefa ou da revisão. Essas regras aplicam-se a
features e tarefas de implementação; tarefas exclusivamente documentais podem
usar a branch de documentação definida pela coordenação.

## 12. Git Workflow: Copilot CLI — commit após revisão

O Copilot CLI atua como instância operacional de versionamento. Ele só pode
criar commits depois que a revisão estiver registrada e a tarefa tiver sido
aprovada para versionamento. Sem essa evidência, deve interromper o processo.

### Responsabilidades

- ler o relatório da tarefa e da revisão;
- verificar `git status` e `git diff`;
- confirmar arquivos e escopo;
- confirmar testes e limitações;
- criar um commit atômico com mensagem adequada;
- informar o hash do commit e o conteúdo versionado.

### Limites

O Copilot CLI não deve implementar funcionalidades, corrigir código, alterar
contratos, modificar documentação normativa, fazer merge, executar push ou
realizar deploy sem autorização explícita.

Se o diff divergir do relatório ou houver testes pendentes, deve interromper o
processo e relatar o bloqueio.

### Estratégia recomendada

1. Codex implementa a tarefa em branch própria.
2. Copilot no VS Code revisa o diff e os critérios de aceite.
3. Somente após aprovação, o Copilot CLI verifica o estado final.
4. O Copilot CLI cria um commit atômico da tarefa aprovada.
5. A coordenação integra o commit na branch compartilhada.
6. Testes de integração são executados após a integração.