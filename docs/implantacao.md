# AquaGraph — Implantação, Persistência e Operação

| Campo | Valor |
|---|---|
| Status | Planejamento aprovado; não implantado |
| Referência | DEC-013 |
| Disponibilidade mínima planejada | 1 mês após disponibilização aos avaliadores |
| Escopo | VPS externa, notebook do desenvolvedor e acesso pelo navegador |

## 1. Auditoria e estado atual

Esta extensão é documental. A auditoria registrada em [docs/auditoria.md](auditoria.md) encontrou documentação, contratos e especificações, mas não encontrou `src/`, `tests/`, um `.inp` Net3 ou uma implantação executável. Portanto, nenhuma disponibilidade, backup, conectividade Tailscale ou restauração está verificada.

## 2. Implantação híbrida

```mermaid
flowchart LR
    Browser["Avaliador<br/>Navegador"] -->|HTTPS| Caddy["Caddy<br/>TLS / entrada pública"]
    Caddy --> Web["Web App<br/>Streamlit"]
    Web --> DB[("PostgreSQL<br/>rede interna")]
    Web --> Queue[("Fila persistente<br/>tabelas PostgreSQL")]
    Scheduler["Agendador<br/>APScheduler 3.x"] --> Queue
    Worker["Worker Python<br/>1 tarefa pesada inicialmente"] --> Queue
    Worker --> DB
    Worker --> Files["Armazenamento persistente<br/>.inp, modelos, resultados"]
    Web --> Worker
    Worker -->|Tailscale privado<br/>endpoint autenticado| Ollama["Notebook<br/>Ollama + Nemotron 3 Nano 4B"]
```

### Servidor externo

Hospeda Web App, PostgreSQL, Caddy, agendador, worker, importação/validação, modelos de detecção e F07, simulações WNTR/EPANET, planejamento de sensores, artefatos, logs e backups. Nenhum componente pode depender de caminho ou processo exclusivo do notebook.

### Notebook

Hospeda somente Ollama/Nemotron para interpretação e coordenação conversacional. As ferramentas autorizadas e todos os motores analíticos permanecem no servidor. A API do Ollama não será publicada na internet.

### Disponibilidade com notebook desligado

| Capacidade | Disponível? |
|---|---|
| Web App, banco e consultas | Sim |
| Agendamento, ingestão e worker | Sim |
| Detecção, localização, F07 e simulações | Sim |
| Planejamento de sensores por formulário | Sim |
| Interpretação Nemotron e novas interações agênticas | Não |

O painel deve exibir `Assistente temporariamente indisponível` sem bloquear o restante da aplicação. Tarefas já aceitas pelo worker continuam independentes do notebook.

## 3. Composição tecnológica planejada

| Responsabilidade | Tecnologia planejada |
|---|---|
| Persistência | PostgreSQL |
| Sistema operacional de referência | Ubuntu Server LTS |
| Empacotamento | Docker Engine + Docker Compose |
| Acesso Python ao banco | SQLAlchemy + psycopg |
| Migrações | Alembic |
| Agendamento | APScheduler 3.x, uma instância |
| Processamento | Worker Python |
| Rede privada | Tailscale |
| Entrada pública | Caddy com HTTPS |
| Backup | `pg_dump` e cópia fora da VPS |
| Assistente | Ollama + Nemotron 3 Nano 4B |

As versões exatas ainda dependem da verificação da stack e devem ser fixadas antes da implementação. Redis, Celery, Kubernetes e uma API FastAPI separada não fazem parte deste desenho sem necessidade comprovada.

## 4. Fila persistente e processamento

```mermaid
sequenceDiagram
    participant S as Agendador/UI/Assistente
    participant Q as PostgreSQL: tarefas
    participant W as Worker
    participant A as Motor analítico
    participant R as PostgreSQL: resultados
    S->>Q: Registrar tarefa idempotente
    W->>Q: Reivindicar atomicamente tarefa pendente
    W->>A: Executar com parâmetros e versões
    A->>R: Persistir resultado e evidências
    W->>Q: Atualizar estado concluída/falhou
    S->>Q: Consultar status
```

Estados mínimos: `pendente`, `executando`, `concluida`, `falhou`. Estados opcionais: `aguardando_nova_tentativa`, `cancelada`.

Cada tarefa deve registrar: `id`, `tipo`, `origem`, `parametros`, `prioridade`, `janela_id`, `chave_idempotencia`, estado, datas, tentativas, executor, heartbeat/prazo, versões de rede/modelo, resultado/artefato e erro/log.

A reivindicação deve ser atômica e breve; a simulação não mantém transação aberta. A repetição usa chave idempotente e restrições de unicidade. Não se promete “exatamente uma vez”. Tarefas abandonadas devem ser recuperadas por heartbeat ou prazo. Um worker executa uma tarefa pesada por vez inicialmente.

## 5. Persistência e artefatos

PostgreSQL armazena ativos, medições, eventos, alertas, previsões, recomendações, execuções, cenários e metadados. Arquivos `.inp`, modelos treinados e grandes resultados ficam em armazenamento persistente externo ao container, com metadados de localização, versão, hash, origem, data e execução associada no banco.

Não armazenar artefatos essenciais somente no filesystem efêmero de um container nem expor PostgreSQL aos avaliadores. Índices iniciais devem cobrir consultas por sensor, trecho, setor e período; otimizações adicionais dependem de medição.

## 5.1 Preparação reproduzível da Net3

Esta seção é um procedimento planejado; não constitui evidência de que a Net3
já esteja disponível ou executada no repositório.

1. Verificar no repositório, no armazenamento persistente e no ambiente de
   execução se existe um arquivo `*.inp`; registrar caminho efetivo, origem e
   ausência caso não exista.
2. Conferir a versão instalada do WNTR contra a versão aprovada na DEC-003.
   A execução deve falhar explicitamente se a versão necessária não estiver
   disponível; não substituir por uma versão não registrada.
3. Obter a Net3 somente por uma fonte autorizada e verificável: biblioteca de
   modelos da versão instalada ou repositório público da USEPA/WNTR. Confirmar
   o caminho real do arquivo obtido; não presumir nome, URL ou estrutura externa.
4. Preservar uma cópia local de referência, sem sobrescrever o original. Registrar
   `fonte`, versão/commit, data de obtenção, condições de uso/atribuição e
   SHA-256.
5. Carregar o caminho efetivo com `wntr.network.WaterNetworkModel(path)` e
   registrar erro completo se o carregamento falhar.
6. Inspecionar e registrar unidades, contagens de elementos, padrões, controles,
   condições de contorno, duração e passos de tempo. Não fixar contagens antes
   dessa inspeção.
7. Executar uma simulação inicial compatível com a versão instalada, preferindo
   período estendido quando a Tela 1 precisar de uma sequência temporal.
8. Verificar convergência, variabilidade entre amostras, unidades e associação
   física: pressão nos nós; vazão e velocidade nos trechos.
9. Exportar resultados com cenário, versão da rede, instante relativo, unidades,
   configuração, versão do motor e semente quando houver aleatoriedade.
10. Persistir o modelo e os resultados em armazenamento externo ao container,
    mantendo manifesto e hash no PostgreSQL.

Referências fornecidas para consulta:

- [Repositório USEPA/WNTR](https://github.com/USEPA/WNTR)
- [WaterNetworkModel](https://usepa.github.io/WNTR/waternetworkmodel.html)
- [Biblioteca de modelos](https://usepa.github.io/WNTR/libraries.html)
- [Getting started](https://usepa.github.io/WNTR/getting_started.html)

O aplicativo não baixa a Net3 por consulta, não depende de API pública de
telemetria e não recalcula toda a hidráulica a cada atualização da Tela 1.

## 5.2 Reprodução temporal determinística da Tela 1

A base de referência contém a sequência completa de estados preparados. Os
dados operacionais disponibilizados contêm somente as amostras até a posição
atual da reprodução. A separação pode ser lógica por consultas restritas,
`reproducao_id` e `indice_amostra`; não é obrigatório duplicar fisicamente os
resultados, mas é obrigatório impedir acesso às amostras futuras.

Cada reprodução deve registrar:

| Campo | Função |
|---|---|
| `reproducao_id` | Identifica uma execução da sequência |
| `cenario_id`, `rede_versao` | Identifica cenário e referência |
| `instante_inicial_simulado` | Origem do tempo do cenário |
| `instante_inicio_real` | Início do relógio no servidor |
| `passo_amostra`, `frequencia_consulta` | Relação entre amostras e consultas |
| `fator_aceleracao` | Relação tempo real/tempo simulado |
| `ultima_posicao_processada` | Cursor idempotente |
| `estado` | `pendente`, `executando`, `pausada`, `concluida` ou `falhou` |

Para cada amostra, separar `instante_relativo_cenario`, `data_hora_simulada`,
`disponibilizada_em`, `ingerida_em` e `analisada_em`. Datas sintéticas devem ser
marcadas como demonstração. Repetir a configuração deve produzir a mesma
sequência; sementes usadas na preparação devem ser registradas.

O agendador identifica o lote devido, registra tarefa idempotente, o worker
libera a amostra, valida e persiste o processamento, verifica janela mínima,
executa análises aplicáveis e atualiza o cursor. A interface apenas consulta o
estado processado. Navegador aberto/fechado não altera velocidade, reinicia o
relógio ou duplica lotes. A reprodução é compartilhada no servidor.

Pausa, retomada e reinício devem ser operações explícitas. Ao fim da série,
marcar `concluida`; selecionar outro cenário ou iniciar nova reprodução exige
novo identificador. Não reiniciar silenciosamente nem contar uma repetição como
nova observação independente.

## 5.3 Mock data complementar

O enriquecimento cadastral permanece separado do `.inp` e inclui somente
atributos ausentes: material, instalação, idade, profundidade, vazamentos,
rompimentos, manutenção e sensores acústicos. Cada conjunto deve registrar
identificador do trecho, `fonte=mock`, versão do gerador, semente, data de
referência, regras/faixas e limitações.

Idade deve ser derivada da instalação e da data de referência; eventos não
podem preceder a instalação; fatos posteriores à janela analisada não podem
ser usados como conhecidos; reparos e substituições preservam o ativo. O
gerador deve ser determinístico e não alterar atributos a cada atualização.
Mock data pode demonstrar integração e fluxo experimental, mas não comprova
treinamento, calibração ou desempenho em rede real.

## 6. Rotinas e recuperação

Valores iniciais propostos, não validados:

- ingestão conforme fonte, por exemplo 15 minutos;
- detecção após lote válido e janela suficiente;
- localização por alerta ou solicitação;
- F07 diariamente quando houver dados novos relevantes;
- simulações sob solicitação;
- treinamento em execução planejada e versionada;
- backup diário.

O horizonte de 12 meses da F07 não determina sua frequência. Após reinício, o sistema identifica o último processamento, reconcilia tarefas interrompidas, limita backlog e preserva dados não processados. Registros atrasados exigem política explícita de reprocessamento.

## 7. Segurança, backups e continuidade

- Segredos ficam fora do repositório e dos logs.
- Tailscale restringe a VPS ao endpoint necessário do notebook, com firewall, autenticação, autorização, timeout e limite de concorrência.
- PostgreSQL e Ollama não ficam públicos.
- Uma única VPS é ponto único de falha; restart automático e backup não equivalem a alta disponibilidade.
- Backup inclui banco, `.inp`, modelos, artefatos e manifestos de versão; `pg_dump` sozinho não inclui arquivos externos.
- Retenção, destino, RPO/RTO e teste de restauração permanecem pendentes.
- O período de um mês é disponibilidade mínima planejada, não autorização para encerramento automático.

## 8. Recursos

4 vCPU e 8 GB de RAM são hipótese inicial para testes da VPS sem Nemotron, não capacidade validada. Devem ser medidos CPU, memória, disco, tempo de simulação, inferência, fila, responsividade e crescimento de logs. O uso de NPU no notebook é hipótese; somente evidência de execução pode confirmar GPU, CPU ou NPU.

## 9. Tarefas por papel de agente

| Papel | Entregas | Dependências | Conclusão |
|---|---|---|---|
| 1. Especificação e Produto | Aprovar DEC-013, requisitos RNF-009–012, CA-019–036 e pendências | Decisões anteriores | Documentos sincronizados e critérios aprovados |
| 2. Dados e Integração | Modelos de tarefa/artefato, migrações Alembic e persistência de proveniência | Contratos desta documentação | Testes de unicidade, unidades, timestamps e referências |
| 3. Interface | Status de tarefas, última atualização, indisponibilidade do assistente e formulários sem LLM | Contratos de tarefa e resultados | Testes de componente com notebook indisponível |
| 4. Simulação e Análise | Worker de simulação, detecção, localização, F07 e limites de execução | Persistência e fila | Execuções versionadas e resultados reproduzíveis |
| 5. Validação | Testes de reinício, idempotência, backups, segurança de rede e critérios CA-019–036 | Ambiente implantado | Evidências executáveis, sem declarar testes planejados como realizados |

Nenhum papel deve alterar contratos compartilhados sem coordenação com o Papel 1 e o Papel 2. A implantação não está concluída até os critérios operacionais terem evidência real.
