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

- Os cinco papéis estão documentados em [`agents/README.md`](../agents/README.md).
- As regras gerais estão em [`AGENTS.md`](../AGENTS.md).
- O repositório não contém `src/` ou `tests/` rastreados, conforme
  [`docs/auditoria.md`](auditoria.md).
- `mocks/` contém a especificação, mas não os arquivos demonstrativos
  concretos previstos.
- Não há arquivo Net3 `.inp`, implantação executável, banco PostgreSQL,
  worker, Docker Compose, Tailscale, Caddy ou Ollama verificável no repositório.
- Não havia configuração específica em `.github/` nem configuração Codex
  rastreada. Portanto, as tarefas devem solicitar explicitamente a leitura de
  [`AGENTS.md`](../AGENTS.md) e dos arquivos listados no pacote de tarefa.

### Classificação

| Área | Estado | Consequência |
|---|---|---|
| Governança | Documentada | Pode orientar tarefas, mas não despacha sessões automaticamente |
| Contratos | Documentados | Precisam virar modelos/testes executáveis antes dos adaptadores |
| F01 | Especificada | T01-01 é a primeira tarefa implementável |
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
| 2. Dados e Integração | Modelos, contratos executáveis, adaptadores, normalização e mocks; não implementa UI ou motores | **T01-01**, após leitura dos contratos | `contracts/**`, `mocks/**`, `src/domain/**`, `src/adapters/**` | Contratos estáveis; revisão de integração e proveniência |
| 3. Interface | Apresentação, telas, mapas e interações; não calcula risco ou hidráulica | Aguardar F01/F02; nenhuma tarefa paralela segura hoje | `src/ui/**`, `src/components/**` | Contratos de dados; revisão visual e de desacoplamento |
| 4. Simulação e Análise | WNTR/EPANET, análise, F07 e backend F09; não recebe regras da UI ou do LLM | Aguardar modelos e dados; Net3 permanece bloqueada | `src/simulation/**`, `src/analysis/**`, `src/assistant/**` | Contratos do Papel 2 e specs; revisão de leakage, idempotência e análise |
| 5. Validação | Testes, critérios de aceite e evidências; não altera código para fazer teste passar | Preparar estratégia; implementar testes após T01-01, sem alterar `src/**` | `tests/**`, `docs/validacao.md`, `docs/testing.md` | Entregáveis dos demais papéis; revisão independente de mudanças críticas |

O Papel 5 pode criar testes da tarefa atribuída em conjunto com a entrega,
quando isso estiver explicitamente autorizado no pacote. A propriedade de
`tests/**` não autoriza alterar a implementação para corrigir falhas.

## 4. Propriedade e isolamento

### Arquivos sensíveis

Contratos, modelos de domínio, migrações, dependências, Compose, configuração
central e instruções globais têm um único responsável por período. Mudança fora
do escopo deve ser registrada para a coordenação; não deve ser feita
silenciosamente.

### Worktrees e recursos

Usar uma branch e um worktree por tarefa implementadora somente depois de
verificar que o estado do repositório permite isso. O estado atual está limpo,
mas nenhum worktree foi criado nesta execução. O coordenador deve preservar
alterações locais caso apareçam antes da abertura de uma tarefa.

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
| 1 | T01-01 | Dataclasses do modelo de domínio | `contracts/README.md` | **Pronta para execução** |
| 2 | T01-09 | `DataStore` in-memory | T01-01 | Bloqueada por T01-01 |
| 3 | T01-02 a T01-05 | Adaptadores GIS, SCADA, manutenção e hidráulico | T01-01 e mocks concretos | Bloqueadas por T01-01 e mocks |
| 4 | T01-06 a T01-08 | Integração, conflitos e normalização | T01-02 a T01-05 | Bloqueadas |
| 5 | T01-10 | Integração completa | T01-06 a T01-09 | Bloqueada |
| 6 | F02/F03 | Consulta e inspeção | F01 | Bloqueadas |
| 7 | F07 | Priorização preditiva de 12 meses | base temporal elegível e F01 | Bloqueada por PND-011 |
| 8 | F10 | Detecção/localização experimental | dados e contratos de medição | Bloqueada por dados |
| 9 | implantação | PostgreSQL, worker, agendador e backups | decisão de provedor/RPO-RTO | Bloqueada por PND-012–014 |

### Primeira rodada realmente pronta

Há **uma** tarefa pronta, não duas: T01-01 é fundacional e não há outra
tarefa independente com entradas estáveis. T01-09 parece pequena, mas depende
do modelo. Abrir duas implementadoras agora aumentaria conflito e releitura,
sem ganho comprovado.

## 7. Pacote e prompt da T01-01

### Pacote

- **Papel:** 2 — Dados e Integração.
- **Ferramenta sugerida:** Copilot ou Codex, conforme disponibilidade.
- **Branch/worktree:** branch própria criada a partir da branch de integração;
  não editar o diretório compartilhado.
- **Leitura obrigatória:** `AGENTS.md`, `contracts/README.md`,
  `docs/specs/F01-integracao-dados/spec.md`,
  `docs/specs/F01-integracao-dados/plan.md` e este documento.
- **Alteração permitida:** `src/domain/models.py` e diretórios mínimos
  necessários para `src/domain`; não alterar contratos, UI, análise, testes de
  outros agentes ou dependências.
- **Critérios:** dataclasses tipadas para as entidades requeridas em F01,
  campos/unidades/invariantes coerentes com o contrato, importação compilável,
  sem preenchimento silencioso de desconhecidos.
- **Verificação:** compilação/importação e teste direcionado, se o ambiente
  já permitir; relatar verificações não executadas.
- **Parada:** parar e registrar bloqueio se o contrato exigir decisão nova,
  dependência não disponível ou mudança fora dos arquivos permitidos.

### Prompt pronto

> Execute somente T01-01 da F01 no AquaGraph. Antes de editar, leia
> `AGENTS.md`, `contracts/README.md`, `docs/specs/F01-integracao-dados/spec.md`,
> `docs/specs/F01-integracao-dados/plan.md` e
> `docs/coordenacao-agentes.md`. Trabalhe em branch/worktree próprio.
> Implemente apenas as dataclasses do modelo de domínio em
> `src/domain/models.py`, respeitando tipos, unidades, campos obrigatórios,
> nulabilidade, proveniência e qualidade cadastral documentados. Não invente
> campos, não altere contratos, UI, adaptadores, análise, dependências ou
> migrações. Preserve desconhecidos como `None` quando o contrato permitir.
> Execute somente verificações proporcionais e informe arquivos, testes,
> limitações, bloqueios e qualquer impacto de contrato. Se faltar uma decisão
> de produto, pare e registre o bloqueio em vez de improvisar.

### Prompt de referência para o Papel 3

> Execute somente a tarefa de interface atribuída ao Papel 3 no AquaGraph.
> Antes de editar, leia `AGENTS.md`, `agents/README.md`, as especificações de
> comportamento aplicáveis, os contratos consumidos e
> `docs/coordenacao-agentes.md`. Leia também
> `docs/design/frontend-reference.png` e use-a apenas como referência visual
> não normativa. A imagem orienta apenas layout e hierarquia visual; não cria
> novos requisitos, métricas ou funcionalidades. Preserve os contratos, o
> Streamlit e o desacoplamento entre UI e regras analíticas: não implemente
> fórmulas de diagnóstico, cálculo hidráulico ou regras de risco na interface.
> Implemente somente os arquivos sob responsabilidade do Papel 3, execute
> verificações proporcionais e informe arquivos, testes, limitações, bloqueios
> e qualquer impacto de contrato.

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
