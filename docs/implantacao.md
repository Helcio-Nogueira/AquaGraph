# AquaGraph — Implantação, Persistência e Operação

| Campo | Valor |
|---|---|
| Status | Backend, UI e Telas 1 e 2 integrados à main; Tela 1 ao vivo com avaliação agendada (migrações 004/005) na branch `feature/ui-explicacoes-visual`, aguardando integração pelo PO; implantação externa planejada |
| Referência | DEC-013/017/018/019/020/021/022 na main; DEC-023 a DEC-027 provisórias na main; DEC-028/029/030 provisórias na branch |
| Disponibilidade mínima planejada | 1 mês após disponibilização aos avaliadores |
| Escopo | Operação local Windows existente e arquitetura externa futura, com estados distintos |

## 1. Auditoria e estado atual

Atualização documental de 2026-11-07. O código está em `implement/src/`, testes
em `implement/tests/`, a Net3 em `implement/data/reference/net3/` e as séries
preparadas em `implement/data/prepared/net3/reference-v1/`. As afirmações de
ausência desses artefatos na auditoria inicial são históricas.

| Recorte | Estado e evidência |
|---|---|
| main, base bc7135c | Referência e séries Net3, domínio/DataStore e replay PostgreSQL local; migrações 001/002, papéis restritos, worker/agendador; 43 testes aprovados sem ignorados |
| Feature aprovada ec52038 | PND-019 (242c79e), ingestão complementar, migração 003, serviços e UI Streamlit; 168 registros/117 tubulações; 59 testes com PostgreSQL/AppTest, zero ignorados |
| main atual, `9e54a84` | Tela 1 com ponto de atenção e F07 (heurística v2 e RF sintética experimental), Tela 2 (F05); migrações 001 a 003; 118 testes aprovados |
| Branch `feature/ui-explicacoes-visual` | Migrações 004 (30 ou 60 s por hora simulada) e 005 (avaliações agendadas), `risk_monitor`, lançador `tools/demo_ao_vivo.py`, Tela 1 ao vivo, sensores virtuais F06, explicações e revisão visual; schema 5; suíte completa de 203 testes aprovados sobre `a644030` |
| Servidor externo | Não implantado; disponibilidade pública, TLS, Tailscale, backups e restauração não verificados |

A main incorpora a integração complementar e a Tela 1, incluindo migração 003,
serviços, mocks e UI. Aplicar migrações é explícito e não deve remover versões
já existentes. A evidência mais recente da Tela 1 registra 65 testes aprovados,
zero ignorados, em `implement/data/environment/tela1-monitoramento-validation.json`.

Referências locais da main: [manifesto schema 2](../implement/data/environment/replay-postgres-validation-schema-v2.json),
[relatório de replay](../implement/reports/replay-postgresql-pnd017.md) e
[procedimento PostgreSQL](../implement/tools/POSTGRES-DEV.md).
Na branch `feature/f01-integracao-mocks-postgresql-ui`, commit ec52038, estão
`contracts/integracao-mocks.md`, `implement/reports/integration-mocks-postgresql.md`
e `implement/data/environment/integration-mocks-postgres-validation.json`.
A prova registrada nessa feature foi 3600 s simulados em 61,443276 s reais, sem
amostra futura exposta. Nenhuma dessas execuções foi repetida para editar o guia.

### 1.1 Procedimento local existente

Ambiente validado: Windows, Python 3.12.10 no venv, WNTR 1.5.0 e PostgreSQL 17.11
em `127.0.0.1:55432/aquagraph_dev`. Binários, cluster, runtime e credenciais
ficam em LOCALAPPDATA/AquaGraph/PostgreSQL-17.11-5, fora do Git/OneDrive.
Não há serviço Windows ou inicialização automática. O cliente usa subprocess/
psql existente; SQLAlchemy, psycopg, Alembic e APScheduler não são dependências
do backend local implementado.

`requirements.txt` na raiz contém 44 pins do ambiente local, incluindo dependências
diretas/transitivas e Streamlit 1.67.0. É snapshot de versões, não lock com hashes
nem garantia de portabilidade. Quando precisar preparar os pacotes, na raiz:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

Em `implement`, para a instância já preparada:

```powershell
.\tools\postgres_dev.ps1 -Action Start
..\.venv\Scripts\python.exe -B tools/replay_db.py apply
..\.venv\Scripts\python.exe -B tools/replay_db.py import data/prepared/net3/reference-v1
```

`apply` aplica, em ordem, as migrações do código em uso: 001 a 003 na main; 001 a 005 em
`feature/ui-explicacoes-visual` (schema 5). Migrações aplicadas são verificadas pelo hash
normalizado e não são reescritas. O PostgreSQL de desenvolvimento compartilhado já está no
schema 5. Uma worktree sem os arquivos 004/005 continua funcionando sobre ele (assinaturas e
views anteriores preservadas; a Tela 1 só lê a view de avaliações se ela existir), mas
`tools/verify_replay_postgres.py` dessa worktree acusa divergência na lista de migrações.
Setup inicial, quando a instância ainda não existe, segue POSTGRES-DEV.md;
não reexecutar inicialização para substituir um cluster existente.

### 1.2 Demonstração parada (consulta complementar)

Os comandos desta seção vêm de ec52038, já incorporado à main. A reprodução fica pausada; para a Tela 1 ao vivo, ver 1.3.
Após os passos de schema/importação acima, em `implement`:

```powershell
# ID novo obrigatório; o comando importa os mocks e cria replay pausado no cursor 0.
..\.venv\Scripts\python.exe -B tools/prepare_integration_demo.py minha-integracao-nova
..\.venv\Scripts\python.exe -B -m streamlit run src/ui/app.py --server.headless=true --server.address=127.0.0.1 --server.port=8501 --browser.gatherUsageStats=false
```

Abrir `http://127.0.0.1:8501`; selecionar reprodução, dataset e trecho. A UI usa
somente o papel leitor: cadastro/histórico mock e hidráulica simulada com suas
origens, desconhecidos explícitos e fatos visíveis até a amostra liberada.
Atualização manual não importa, simula, inicia worker ou avança o cursor.
AppTest validado; em 10/11/2026 os agentes conferiram as telas em Chrome headless, o que não é homologação visual pelo PO.

Para avançar uma reprodução pausada, usar o controle explícito do CLI e executar
serve; para congelar o tempo, usar pause antes de interromper o worker. Parar o
worker sozinho não pausa o relógio. Procedimento completo em
[REPLAY-POSTGRES.md](../implement/src/persistence/REPLAY-POSTGRES.md).
Ao encerrar o uso local, parar o Streamlit com Ctrl+C no processo que o iniciou
e o banco com `.\tools\postgres_dev.ps1 -Action Stop`, após pausar os replays
ativos que precisem conservar o tempo. O guia não confirma processos em execução.

### 1.3 Demonstração ao vivo com avaliação agendada (DEC-028/029, provisórias)

Requer as migrações 004 e 005 (`tools/replay_db.py apply`). Dois terminais:

```powershell
# Terminal 1, em implement: importa preparação e mocks (idempotente), cria reprodução
# nova net3-ao-vivo-<AAAAMMDD-HHMMSS> a 30 s/h, inicia e roda o serviço com avaliação até Ctrl+C.
..\.venv\Scripts\python.exe -B tools/demo_ao_vivo.py
# Terminal 2, na raiz do repositório:
.\.venv\Scripts\python.exe -m streamlit run implement/src/ui/app.py --server.headless=true --server.address=127.0.0.1 --server.port=8501 --browser.gatherUsageStats=false
```

Em `http://127.0.0.1:8501` a Tela 1 abre na reprodução `executando` com atividade recente
do worker (últimos 30 s), com "Acompanhar ao vivo" ligado. Ctrl+C no terminal 1 encerra o
serviço e pausa a reprodução, também em erro inesperado; se a pausa falhar, o lançador
imprime `tools/replay_db.py control <id> pause`. Para continuar a mesma reprodução:
`tools/replay_db.py control <id> resume` e `tools/replay_db.py serve --replay-id <id>
--avaliar-riscos`. Opções: `--segundos-por-hora 60`, `--sem-avaliacao`, `--replay-id`,
`--iteracoes N` (verificação).

- A 30 s/h, as 169 amostras terminam em 84 minutos; a 60 s/h, em 168 minutos.
- O agendador pode atrasar a liberação em cerca de 2 s; nunca adianta. A avaliação roda no
  mesmo laço do serviço: medidos 0,53 a 0,87 s por amostra e até 1,28 a 2 s sob carga, tempo
  que pode atrasar a liberação seguinte.
- A Tela 1 consulta o banco a cada ~2 s por sessão aberta (cerca de 0,1 a 0,4 s por
  consulta no banco de desenvolvimento). Não houve teste de carga com várias sessões.
- Em execução sem atividade do worker há mais de 15 s, a tela mostra "serviço de reprodução
  parado?". Depois de pausa ou atraso maior que um período, ela não estima a próxima amostra.
- Tudo é local, com dados simulados e mock: não é serviço instalado, telemetria real nem
  validação operacional. Procedimento completo em
  [REPLAY-POSTGRES.md](../implement/src/persistence/REPLAY-POSTGRES.md).

## 2. Implantação híbrida planejada — não executada

Diagrama, composição e disponibilidade desta seção descrevem a arquitetura
externa futura. A aplicação local permanece dependente do computador Windows
onde seus processos estão iniciados; desligá-lo interrompe banco e UI locais.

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

### Disponibilidade prevista após implantação externa, com notebook desligado

| Capacidade | Disponibilidade prevista, ainda não verificada |
|---|---|
| Web App, banco e consultas | Sim |
| Agendamento, ingestão e worker | Sim |
| Detecção, localização, F07 e simulações | Sim |
| Planejamento de sensores por formulário | Sim |
| Interpretação Nemotron e novas interações agênticas | Não |

Na implantação futura, o painel deverá exibir `Assistente temporariamente indisponível` sem bloquear o restante da aplicação. A integração Ollama e esse painel ainda não foram implementados/verificados.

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

Esta tabela é a composição externa planejada, não o inventário instalado.
No desenvolvimento local, cliente psql, migrações SQL com hashes e loop Python
de agendamento/worker atendem ao replay (DEC-019), sem SQLAlchemy/psycopg,
Alembic ou APScheduler. PostgreSQL 17.11 e Streamlit 1.67.0 têm versões locais
identificadas; as demais escolhas externas precisam de verificação/pins antes
de sua implementação. Redis, Celery, Kubernetes e FastAPI separados não fazem
parte deste desenho sem necessidade comprovada.

## 4. Fila persistente e processamento

Implementado localmente: replay_jobs, transições com lock, cursor/liberações
atômicos e worker/agendador explícitos, sem processo iniciado por consulta da
UI. Na branch `feature/ui-explicacoes-visual`, o mesmo serviço pode avaliar riscos depois
de cada liberação (`serve --avaliar-riscos`, DEC-029): 1 amostra pendente por ciclo,
gravação idempotente pela função do worker e falha contada sem travar a liberação. A fila
analítica genérica, heartbeat, treinamento, backup e integração do assistente descritos
abaixo continuam como planejamento; não são capacidades demonstradas pelo worker de replay.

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

No backend local, PostgreSQL armazena preparação hidráulica, amostras/resultados,
replays, liberações, jobs e migrações. A feature aprovada adiciona datasets e
registros complementares append-only, separados da hidráulica. A migração 005 acrescenta
as avaliações agendadas de risco, também append-only, com views do leitor limitadas às
amostras liberadas. Referência `.inp`,
séries e manifestos permanecem em arquivos identificados por hashes no projeto;
cluster e segredos ficam fora dele. Não há containers nem modelos treinados
verificados. Ativos/medições reais, alertas, previsões e recomendações completos
permanecem parte do desenho futuro.

Na implantação externa planejada, arquivos `.inp`, modelos e grandes resultados
deverão ficar em armazenamento persistente externo ao container, com metadados
de localização, versão, hash, origem, data e execução associados no banco.

Não armazenar artefatos essenciais somente no filesystem efêmero de um container nem expor PostgreSQL aos avaliadores. Índices iniciais devem cobrir consultas por sensor, trecho, setor e período; otimizações adicionais dependem de medição.

## 5.1 Preparação reproduzível da Net3

A Net3 já está disponível, inspecionada e executada localmente. Referência:
implement/data/reference/net3/Net3.inp, hash
ea3e825c4fef0b5cba47fb06301bc85253f18b6364dc96c44d9fb492c40faa52.
Proveniência, licença e manifestos acompanham o arquivo. A preparação possui
169 instantes horários de uma EPS de 168 h, 97 nós e 119 ligações; oito pressões
negativas foram preservadas, sem atribuir aceitabilidade operacional ao resultado.
Coordenadas de desenho não têm CRS geográfico comprovado.

Os passos abaixo orientam nova preparação em diretório novo, sem sobrescrever
referências/evidências existentes. O armazenamento externo a containers do
passo 10 é requisito da implantação futura, não ambiente já implantado.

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

O backend local implementa o contrato
[replay-temporal.md](../contracts/replay-temporal.md): amostra horária, fator 60
(1 h simulada/60 s reais, padrão DEC-017) ou 120 (30 s reais, DEC-028, provisória),
consulta-alvo do worker a cada segundo, pausa/retomada e conclusão sem loop. A UI
consulta esse estado e, com "Acompanhar ao vivo", segue o cursor sem avançá-lo, mas
não conclui as análises F10. `analyzed_at` é preenchido quando o serviço com
avaliação agendada (DEC-029) grava a avaliação da amostra; sem ele, permanece NULL.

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

O agendador implementado identifica o lote devido e registra job idempotente;
o worker publica amostras/liberações e atualiza o cursor na mesma transação.
A interface apenas consulta o estado já liberado. Abrir/fechar o
navegador não altera a velocidade, reinicia o relógio ou duplica lotes.
Com `--avaliar-riscos`, o serviço grava uma avaliação por amostra liberada (nível
heurístico de 10 e 20 mca e as 5 primeiras prioridades F07 e RF, DEC-029) e preenche
`analyzed_at`. Detecção e localização F10 continuam pendentes e não são acionadas.

Pausa, retomada e reinício devem ser operações explícitas. Ao fim da série,
marcar `concluida`; selecionar outro cenário ou iniciar nova reprodução exige
novo identificador. Não reiniciar silenciosamente nem contar uma repetição como
nova observação independente.

## 5.3 Mock data complementar

Gerador 1.0.0 e dataset v1 aprovados/versionados em 242c79e, incluídos na feature
ec52038 e incorporados à main. Semente 19019, referência sintética
2026-11-01T00:00:00+00:00 e hashes/regras no manifesto. São 117 atributos Pipe,
15 eventos, 15 inspeções, 15 intervenções e 6 sensores acústicos de inventário,
sem sinal/medição inventados.

Na feature, ComplementaryAdapter valida os cinco JSONs e produz relatório com
inválidos, órfãos e conflitos preservados. Migração 003 persiste 168 registros
separadamente; view restrita compara known_at ao instante simulado da amostra
liberada. AppTest confirma consulta/histórico/Desconhecido sem mutação do cursor.
Esse recorte não conclui GIS/SCADA completos ou F01/F02/F03 multifonte.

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

Valores iniciais propostos, não validados. Já implementado localmente: avaliação de
riscos a cada amostra liberada pelo serviço da reprodução (DEC-029, provisória).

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

## 9. Tarefas planejadas por papel — implantação externa

| Papel | Entregas | Dependências | Conclusão |
|---|---|---|---|
| 1. Especificação e Produto | Aprovar DEC-013, requisitos RNF-009–012, CA-019–036 e pendências | Decisões anteriores | Documentos sincronizados e critérios aprovados |
| 2. Dados e Integração | Modelos de tarefa/artefato, migrações Alembic e persistência de proveniência | Contratos desta documentação | Testes de unicidade, unidades, timestamps e referências |
| 3. Interface | Status de tarefas, última atualização, indisponibilidade do assistente e formulários sem LLM | Contratos de tarefa e resultados | Testes de componente com notebook indisponível |
| 4. Simulação e Análise | Worker de simulação, detecção, localização, F07 e limites de execução | Persistência e fila | Execuções versionadas e resultados reproduzíveis |
| 5. Validação | Testes de reinício, idempotência, backups, segurança de rede e critérios CA-019–036 | Ambiente implantado | Evidências executáveis, sem declarar testes planejados como realizados |

Nenhum papel deve alterar contratos compartilhados sem coordenação com o Papel 1 e o Papel 2. A implantação não está concluída até os critérios operacionais terem evidência real.
