# Revisão técnica do AquaGraph — 9 de novembro de 2026

> **Atualização posterior à auditoria:** por solicitação do PO, T07-02/T07-07
> foram reabertas e os achados A1–A3 corrigidos na cópia de trabalho, sem integrar
> branches nem criar commits. Heurística v2: 96 testes aprovados em PostgreSQL
> isolado. Veja [entrega da correção](../implement/reports/f07-correcao-ca009-v2.md).
> O restante deste relatório preserva o diagnóstico e as evidências do HEAD
> originalmente auditado; não deve ser lido como reauditoria das alterações v2.

> **Atualização posterior (10/11/2026):** a `main` passou a conter a Tela 2 (F05) e o
> F07 (heurística v2 e RF sintética) em `9e54a84`, o que responde à pendência 2. A branch
> `feature/ui-explicacoes-visual`, que aguarda integração pelo PO, trata outros pontos:
> o monitoramento não depende mais de "Atualizar consulta" — `tools/demo_ao_vivo.py` roda
> a reprodução a 30 s por hora simulada com avaliação agendada de riscos, e a Tela 1
> acompanha ao vivo (DEC-028/029); há planejamento de sensores no recorte F06, com sensores
> virtuais na Tela 2 e CA-008 verificado (DEC-030); as telas ganharam explicações e revisão
> visual e foram conferidas por agentes em Chrome headless, o que não substitui a
> homologação física pelo PO (pendência 3). Continuam como descrito aqui: investigação com
> hipóteses, laudos de campo, F10, modelo preditivo operacional e decisões provisórias, agora
> DEC-023 a DEC-030. Suíte da branch: 203 testes aprovados sobre `a644030`. Veja o
> [plano e o resultado](plano-feedback-po-2026-11-10.md). Este relatório não foi reauditado.

## 1. Resumo executivo

**O servidor da aplicação sobe localmente. No ambiente encontrado nesta revisão, o fluxo de dados para na conexão ao PostgreSQL: não havia servidor atendendo em `127.0.0.1:55432`.** O Streamlit iniciou em `127.0.0.1:8507`, e seu endpoint de saúde respondeu `ok`. A entrada real `implement/src/ui/app.py`, executada por AppTest com a configuração habitual, apresentou a mensagem controlada “Não foi possível consultar a integração local. Verifique o PostgreSQL e a migração pelo procedimento documentado.” Isso é um pré-requisito de execução ausente, não evidência de que as integrações estejam quebradas.

**Com PostgreSQL real descartável e os dados versionados, os 90 testes passaram**, sem testes ignorados, incluindo ingestão, rollback, concorrência, consulta restrita, duas seleções de tubulação por lista e pelo protocolo Plotly, ficha/detalhe/retorno e Tela 2 com cálculo WNTR/EPANET real. Esses percursos usaram a entrada Streamlit e banco reais, mas eventos de mapa foram injetados por AppTest: **o clique físico e a qualidade visual no navegador continuam sem validação nesta auditoria**.

Hoje é demonstrável, após iniciar e preparar as dependências: consultar a Net3 inteira em mapa esquemático, selecionar tubulações, ler cadastro e histórico sintéticos, consultar vazão/velocidade e pressões das extremidades na mesma amostra, abrir detalhes e retornar, observar um ponto de atenção descritivo, consultar ranking heurístico e simular bomba 10 ou vazamento hipotético suportado, comparando referência e alternativa sem alterar o replay. O monitoramento exige atualização manual da consulta; o avanço temporal depende de um processo CLI separado.

O ciclo completo **Detecta → Localiza → Investiga → Prioriza → Aprende ainda não existe como fluxo operacional integrado**. Faltam investigação com hipóteses, planejamento de sensores, gravação de laudos, detecção/localização experimental e modelo preditivo treinado. O assistente real é pós-MVP e também não está implementado nesta branch.

As pendências de maior impacto são:

1. Corrigir F07: perda de material conhecido pode reduzir a prioridade; uma inspeção inconclusiva isolada é interpretada como histórico de zero falhas. São defeitos reproduzidos, apesar da suíte verde.
2. Definir e registrar qual linha de desenvolvimento será entregue: a branch auditada contém simulação e F07; `main` não contém esses incrementos; `origin/feature/mvp-aquagraph` contém outra arquitetura e uma vitrine visual, sem integração com esta linha.
3. Fazer a homologação física das duas telas no navegador e a comparação temporal dos vídeos. O controle de computador bloqueou essa parte da revisão.
4. Separar o aceite da demonstração local reduzida do aceite de F01–F08/F10 completos. DEC-023/024/025 desta branch permanecem provisórias, aguardando ratificação do PO.

**Primeira task de correção recomendada: reabrir T07-07 e corrigir T07-02, garantindo que a incompletude não rebaixe a prioridade.** Para simplesmente abrir a demonstração, o primeiro passo operacional é iniciar o PostgreSQL pelo procedimento local; a auditoria não iniciou nem modificou o cluster existente.

## 2. Versão auditada e cobertura

### Identificação e preservação

| Item | Estado observado |
|---|---|
| Data | 2026-11-09, horário local America/Sao_Paulo; comandos/evidências produzidos aproximadamente entre 21h e 22h |
| Diretório | `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III` |
| Branch | `feature/f07-priorizacao-preventiva` |
| HEAD | `d4aa9de3d54c91f7603cd607b2dcd3418a5c1e37` |
| Commit | `docs(f07): seletor de dataset resolvido e evidência final (90 testes)`, 2026-11-08 |
| Estado inicial | `git status --short` vazio: nenhum arquivo rastreado alterado ou arquivo não rastreado listado |
| Ambiente fora do Git | `.venv` Python 3.12.10; PostgreSQL/runtime/pgpass em LOCALAPPDATA. Fazem parte dos pré-requisitos reais, mas não de uma cópia do repositório |
| Temas | `.streamlit/config.toml` e `implement/.streamlit/config.toml` rastreados |
| Restrições respeitadas | Sem mudança em código de produto, contratos, dados, branches, commits, infraestrutura externa ou deploy |

Foram lidos AGENTS.md, instruções do Copilot, regras de coordenação, produto, arquitetura/SDD, requisitos, decisões, pendências, roadmap, dados, validação, execução/testes, specs/tasks e planos F01–F10, contratos canônicos e auxiliares. Foram confrontados com os 31 arquivos rastreados sob `implement/src`, as 14 suítes de testes, ferramentas, migrações, dados versionados e relatórios históricos. Nomes planejados de classes não foram tratados como implementação existente.

As referências Git são as disponíveis localmente; **não houve fetch**, portanto não se afirma que correspondam ao último estado publicado no servidor remoto. Não se atribui qualidade ou conclusão por autoria.

### Outras linhas de trabalho

| Referência local | Conteúdo relevante | Integração ao HEAD auditado |
|---|---|---|
| `main` / `origin/main` @ `6dcba1f` | Net3, replay PostgreSQL, mocks e Tela 1 com mapa/ficha/detalhe | Sim, ancestral do HEAD |
| `origin/feature/tela1-refinamento-visual` @ `f138c76` | Centro Operacional, KPIs, banner, ajuste do seletor de dataset | Sim |
| `origin/feature/f05-tela2-simulacao` @ `e4fa6c8` | Execução pareada WNTR e Tela 2 | Sim |
| `feature/pnd-019-mocks-complementares` @ `242c79e` e branches Net3/replay | Preparação, enriquecimento e persistência | Sim, pela história de integração |
| `origin/feature/mvp-aquagraph` @ `6516f90` | Linha alternativa com PLANO_MESTRE, PROJECT_STATE, F11, portas/engine SQLAlchemy, Alembic, fila/processos e perfil demo/vitrine | **Não**; ancestral comum `0e6d380da903f6097e63de4f22bd4175d41b8e82` |

A última linha merece atenção: `PROJECT_STATE.md` naquela referência manda executar `implement/tools/demo.ps1`, sem PostgreSQL, worker ou Ollama. Descreve abas F10/F04/F07/F08, Tela 2/F06 e assistente como **conteúdo visual estático** em `src/ui/vitrine`. Há trabalho de backend em commits como `c833105`, `aceefcf`, `640c953` e `d8ece57`, mas o próprio estado registra backend pausado no M2, revisão interrompida e fechamento pendente. Essa linha foi inspecionada por objetos Git, sem checkout e sem executar sua aplicação. **Não se deve somar a vitrine dessa branch à simulação real desta para declarar uma aplicação completa.** Seus IDs DEC-023 em diante também não podem ser confundidos com os desta branch.

### Limitações concretas

- O sandbox inicialmente impediu acesso ao Python base e ao runtime em LOCALAPPDATA. As verificações necessárias foram repetidas com execução autorizada fora do sandbox; o venv e `pip check` funcionaram. Não é defeito do repositório.
- O cluster habitual estava desligado/inacessível na porta documentada. Foi feita somente leitura; não se verificou seu schema/dataset atual nem se iniciou o banco do usuário.
- A integração usou cluster novo em porta **55433**, banco com o mesmo nome lógico, configuração UTC e redirecionamento de conexão apenas dentro do processo de auditoria. PostgreSQL, psql, SQL, adaptadores e AppTest foram reais. Autenticação `trust` foi usada apenas no cluster efêmero de teste, não na instalação do usuário; não valida SCRAM/ACL/DPAPI do ambiente habitual.
- O host de acesso a navegador estava indisponível. A tentativa de acesso nativo ao Chrome foi encerrada pelo controle de computador porque a URL não pôde ser determinada com segurança. Não há screenshots da aplicação nem clique físico confirmado.
- Os vídeos estão presentes e legíveis como arquivos, mas não foram reproduzidos/decodificados: não havia `ffmpeg`/`ffprobe` no PATH nem `cv2`, `av`, `imageio` ou `imageio_ffmpeg` no venv. Nenhuma dependência foi instalada. Não são atribuídos timestamps a cenas não vistas.
- Não houve instalação limpa de Python/pacotes/PostgreSQL, teste em outro Windows/Linux, teste de carga, pentest ou validação com dados de concessionária. Não houve cobertura percentual medida.

## 3. Arquitetura em funcionamento

### Componentes efetivamente usados

```mermaid
flowchart LR
    INP[Net3.inp e proveniência] --> EPS[preparation.py: WNTR/EPANET]
    EPS --> CSV[CSV e manifesto versionados]
    CSV --> IMP[importer.py e função SQL transacional]
    IMP --> PRIV[(aq_private: referência completa)]
    MOCK[JSON complementares] --> ADP[ComplementaryAdapter]
    ADP --> INT[integration_service]
    INT --> PRIV
    CLI[CLI create/control/serve] --> WORK[agendador e worker]
    WORK --> PRIV
    PRIV --> VIEW[aq_operational: somente liberado]
    VIEW --> QUERY[NetworkQueryService.snapshot]
    QUERY --> T1[Tela 1: snapshot fixado]
    INP --> GEO[net3_inventory: desenho estático]
    GEO --> T1
    T1 --> ORIG[capture_origin: cópia da origem]
    ORIG --> PAIR[run_paired: referência e alternativa]
    INP --> PAIR
    PAIR --> T2[Tela 2: deltas e resultado na sessão]
```

O sistema atual é modular, com Streamlit e funções de serviço. Não há API HTTP própria de domínio nem dependência do LLM. O banco é acessado por subprocessos `psql.exe`, com papéis separados; SQLAlchemy/Alembic da outra branch não participam desta execução. As migrações em uso são **001, 002 e 003**, conforme `persistence/migrations.py`, apesar de trechos antigos do guia mencionarem apenas 001/002.

**Preparação manual:** `prepare_net3.py` executa EPS, preserva o INP e exporta séries completas. O repositório já contém preparação aprovada. Original em GPM, WNTR em SI, exportação canônica: vazão ×1000 em L/s; pressão nodal em metros de coluna d'água; diâmetro ×1000 em mm; velocidade m/s. Perda de carga exportada é diferença de cargas nos endpoints, assinada. Velocidade de bomba é ausente, não zero fabricado.

**Ingestão manual:** aplicar schema, importar preparação, importar mocks e criar replay são comandos explícitos. As importações possuem identidade/hash, locks e transação. Reimportação da mesma preparação/dataset é no-op; divergência é recusada. Criar de novo o mesmo replay falha por identidade já existente: isso é preservação deliberada, e o guia exige ID novo. Se o preparo da demo falhar depois de importar referência/mocks, essas importações válidas permanecem; a operação inteira não é uma transação única. Não foi observada corrupção; é possível retomar com ID novo. Diretórios de exportação falhos ficam identificados e não podem ser consumidos como `passed`.

**Automático somente com `serve` ativo:** o agendador insere jobs; worker reivindica com `FOR UPDATE SKIP LOCKED`; transição bloqueia o replay, libera amostras contíguas e confirma cursor na mesma transação. A amostra 0 é liberada no start. Cada 60 segundos reais ativos libera 3600 segundos simulados. Pausa exclui tempo parado; a amostra 168 encerra sem loop. Parar o processo sem pausar permite recuperação do tempo transcorrido ao retomar. Não há serviço instalado/inicialização automática.

**Consulta:** `NetworkQueryService.snapshot` usa uma consulta SQL para estado, última amostra, registros complementares, nós, ligações e médias de pressões já liberadas. Views exigem liberação/cursor e `known_at <= simulated_at`; leitor não recebe a referência futura. O desenho vem do INP estático, conferido pelo hash da rede, sem inferência geográfica. A UI fixa o snapshot em `session_state`; clique, detalhe, ranking e ida/volta não avançam tempo. **“Atualizar consulta”** ou troca de contexto busca outra amostra. Não há polling visual a cada segundo nem botões de pausa/retomada na Tela 1.

### Um dado rastreado até a interface

Na amostra 0 (`2026-11-01T00:00:00+00:00`), `links.csv` contém:

| Pipe | Endpoints | Vazão L/s | Velocidade m/s |
|---|---|---:|---:|
| 101 | 10 → 101 | 0,000006040703937 | 0,000000036794710 |
| 109 | 103 → 109 | -0,658013566863 | 0,005072682630 |

O importador traduz as colunas para `flow_ls`, `velocity_ms`, `start_node_id`, `end_node_id`; SQL persiste e valida FKs. O worker libera a amostra; `aq_operational.links` expõe esses valores; o serviço os coloca em `snapshot['links']`; `pipe_detail` encontra a ligação por **ID exato** e as pressões por **ID de nó**. `render_quick_card` e `render_full_detail` reaproveitam esse snapshot. O material de 101 é `null` no mock: aparece “Desconhecido”. O nó 10 tem pressão `-0,45007020235 mca` nessa amostra, preservada, não truncada. A vazão negativa de 109 indica sentido inverso ao cadastro dos endpoints, não ausência de leitura.

Os testes AppTest selecionam precisamente o primeiro e quinto IDs ordenados (101 e 109), comparam mapa e lista e verificam ficha/detalhe/retorno. A geometria preserva vértices e associa `customdata=pipe_id` aos pontos interpolados no interior da polilinha. A associação não é por proximidade textual ou pelo índice da linha de uma tabela.

### Tela 2 e partes desconectadas

`capture_origin` copia replay, dataset, preparação/hash, trecho, amostra, instante, pressões/vazões/status. `scenario_runner.run_paired` executa ambos os modelos desde t=0: referência intacta e alternativa com intervenção somente na origem. Não usa resultados futuros liberados como “observação”. Confere reprodução da origem (0,001 mca/L/s) e equivalência pré-origem (0,01 mca/L/s). Horizonte 0–24 h, limitado a 168 h do modelo. Bomba 10 é suportada; bomba 335 por nível de tanque é recusada. Vazamento é demanda fixa no ponto médio, apenas em Pipes elegíveis; divisão mantém o ID original na metade de montante, distinção declarada na UI.

Resultado e IDs de execução ficam **só na sessão**, sem persistência/exportação canônica. A simulação é síncrona no callback Streamlit, sem fila pesada/timeout de execução próprio. Isso não alterou o replay nos testes, mas não comprova comportamento sob muitas sessões ou cálculo travado.

`DataStore`, os 13 modelos canônicos e `ReplayClock` em memória têm testes, mas não são a fonte usada pela UI/replay SQL. `Cenario`/`ResultadoSimulacao` canônicos não são o armazenamento dos cenários da Tela 2. Detectores, engine de observabilidade, serviço de laudos e assistente não estão chamados pelo fluxo normal porque sua implementação não foi localizada nesta branch.

## 4. Inventário por feature

“Completa” abaixo vale somente para a fatia explicitamente nomeada; não é aceite operacional de concessionária. Validação AppTest com SQL é integração executada, não clique de navegador.

| Feature / IDs | Comportamento esperado | Implementação encontrada | Validação nesta revisão | Evidência | Falta |
|---|---|---|---|---|---|
| Fundação T01-01/09 | Entidades tipadas e armazenamento isolado | Completa no recorte de modelos/DataStore; não é persistência operacional | Fluxo dos testes executado com sucesso | `domain/models.py`, `persistence/data_store.py`; 7 testes DataStore + enum | Contratos de produto completos nos demais serviços; não exigir que o DataStore substitua o banco |
| Net3 TNET3-01/02/03, CA-017/021 | Origem, rede e resultados reproduzíveis | Completa no recorte Net3; 97 nós, 117 Pipes + 2 bombas, 169 instantes | Sucesso nos testes de hashes, contagens, unidades e EPANET | `simulation/preparation.py`, `data/reference/net3`, `data/prepared/net3/reference-v1`, `test_hydraulic_preparation.py` | Instalação limpa não ensaiada; georreferenciamento não existe |
| Replay PND-017/018, TNET3-04/05, CA-019 | Liberar apenas estado devido, persistir e recuperar | Completa no recorte backend local; UI parcial | Sucesso em PostgreSQL real: concorrência, rollback, interrupção e pausa/fim | `replay/*`, SQL 001/002, `test_replay_postgres.py`, `test_replay_service.py` | Homologação de relógio real nesta auditoria não refeita; controles visuais/polling e operação habitual desligada |
| Mocks PND-019, CA-022 | Cadastro/histórico determinísticos e identificados | Completa no recorte complementar | Sucesso: reprodução byte a byte, cronologia, importação idempotente e rollback | `mock_data/generator.py`, `adapters/complementary_adapter.py`, SQL 003, `test_complementary_mocks.py`, `test_mock_integration.py` | Não constituem histórico elegível para ML nem leituras acústicas |
| F01 T01-02–08/10 | Integrar GIS/SCADA/manutenção/modelo | Parcial: Net3 + 168 registros complementares | Sucesso no recorte; multifonte sem execução porque ausente | `integration_service.py`, `replay/importer.py`; testes de órfãos/conflitos | GISAdapter, SCADAAdapter, mapeamento multifonte e normalização geral |
| F02 T02-08/09 | Mapa/lista/ficha sincronizados no setor Net3 | Completa na fatia esquemática; F02 geral parcial | Sucesso via AppTest em 101/109; clique físico sem execução | `ui/app.py:select_from_map`, `schematic_map.py:map_figure`, teste `test_mapa_lista_ficha_detalhe_e_retorno_usam_mesmo_trecho` | Homologação física; sensores/alertas/ocorrências completos |
| F02 T02-03, CA-003/004 | Alertar comunicação/frescor | Apenas especificada | Sem execução funcional | Ausência de `alert_service.py`; specs F02/F03 | Motor e UI de comunicação/atualidade; inventário acústico desativado não prova CA-004 |
| F03 T03-01/02/03/05/07, CA-002 | Cadastro, endpoints e histórico por Pipe; preservar desconhecidos | Parcial no escopo integral; consulta Net3 funcional | Sucesso: ausentes, histórico, origem, detalhe/retorno e snapshot fixo | `network_query.py:pipe_detail`, `app.py:render_full_detail`; AppTest | Rótulo de atualidade por leitura e timeline SCADA T03-04/06 |
| F04 T04-03 | Ponto de atenção e candidatos | Parcial: maior queda ante média liberada, adjacência e níveis A/B/C | Sucesso: amostra 5 com nó de atenção e seleção de candidato | `attention_service.py:pressure_attention`, `test_attention_service.py`, AppTest de KPIs | Não é detecção de vazamento; ocorrência, evidências e hipóteses T04-01/02/04–06 ausentes |
| F05 T05-08–12, CA-020 | Origem fixa → intervenção → deltas → retorno | Completa na fatia bomba 10/vazamento; F05 geral parcial | Sucesso com EPANET e SQL reais; origem amostra 5 preservada enquanto replay vai a 7 | `scenario_service.py`, `scenario_runner.py`, `scenario_diff.py`, `scenario_entry.py`, `test_scenario_from_monitoring.py` | Navegador; persistência/versionamento durável, contratos canônicos e demais intervenções |
| F05 T05-07, CA-006 | Pendente sem zeros e ação ilustrativa | Parcial: pendente e execução real existem | Sucesso no trecho coberto pelo AppTest; ação ilustrativa ausente | `scenario_entry.py:render_pending` e tasks F05 | Decidir se “Carregar Resultado Ilustrativo” continua requisito; demanda, válvula e velocidade relativa não suportadas |
| F06 T06-01–06, CA-008/016 | Sensor virtual, ganho e sem_ganho | Apenas especificada; modelos de recomendação não são engine | Sem execução funcional | Specs F06; nenhum `sensor_evaluation`/`sensor_planner` na árvore atual | Comparar hipóteses/ruído, selecionar pontos, justificar, provar invariância; CA-016 cita T06-08 não cadastrada |
| F07 T07-02–07, CA-009 | Ranking explicável sem favorecer ausência | Parcial: heurística integrada e camada visual, com defeitos confirmados | Suíte passa; contraprovas reproduzem rebaixamento indevido | `priority_service.py:evaluate/_observe/_uncertainty`, `maintenance_prioritizer.py`, `probes.py` | Correções A1–A3, homologação e sensibilidade T07-06 |
| F07 T07-01/08, PND-011 | Predição treinada e validada em 12 meses | Apenas especificada; nenhum modelo treinado localizado | Sem execução de ML | DEC-008, tasks F07; `MODEL_ID=f07-heuristica-transparente-v1` | Base elegível, target/split, dependência aprovada, treino e avaliação temporal |
| F08 T08-01–07, CA-010 | Salvar laudo e atualizar ocorrência/histórico | Apenas especificada como operação; classes e mocks existem | Sem execução funcional | Specs F08; ausência de formulário e `FieldResultService` | Persistência append-only, transições, sugestão para inconclusivo e ciclo E2E |
| F09 T09-01–06, CA-011–013/018 | Assistente contextual seguro/opcional | Apenas especificada, pós-MVP | Núcleo funciona sem LLM nos testes; chat/offline/tool calling sem execução | Spec F09, DEC-010/011; nenhum cliente/serviço/painel atual | Incremento posterior; não bloqueia demonstração central |
| F10 T10-01–07, CA-014/015 | Detectar/localizar experimentalmente | Apenas especificada | Sem execução de detector/localizador | Specs F10; banner declara não ser F10 | Dataset por eventos, baseline, avaliação independente e integração |
| Perfil demo/vitrine, F11 e fila genérica da outra branch | Demonstração visual e infraestrutura alternativa | Sem implementação localizada **nesta versão**; presentes em referência Git separada | Inspeção documental/código pelo Git; sem execução | `origin/feature/mvp-aquagraph:PROJECT_STATE.md`, `src/ui/vitrine`, specs F11 e ferramentas | Decidir linha de produto; integrar/testar explicitamente antes de atribuir ao HEAD |
| Implantação/backup/segurança externa | Disponibilidade externa e recuperação | Apenas planejada nesta linha | Sem execução | `docs/implantacao.md`, PND-012–014 | Trabalho posterior, sem impacto no aceite de inicialização local |

### Frontend e referências

Referências corretas: **`docs/design`**, conforme esclarecimento do usuário. `docs/implement` não existe nesta versão.

- `frontend-reference.png`: 247.729 bytes, hash `283951ff79f04b787643cd4007c1481ccde4540da9207affc8340d45eaab658c`. Inspeção visual realizada. Mostra mapa dominante, tema azul-escuro/ciano, cartão lateral, navegação, banner e indicadores de alto nível. A imagem contém cidade, clima, probabilidades e métricas que não são fatos Net3.
- `Ref 2.mp4`: 4.440.968 bytes; `Ref 3.mp4`: 6.726.296 bytes; `Ref 4.mp4`: 8.177.452 bytes. Presença e leitura/hash conferidos. Conteúdo temporal não inspecionado pelas limitações de reprodução descritas; não se declara conformidade com os vídeos.
- No código atual: mapa com altura 570 px, proporção mapa/ficha `3:1,25`, tema escuro, KPIs calculados do modelo, ficha em cartões, detalhes em outra vista e botão explícito de ida à simulação. São correspondências estruturais com o print; **legibilidade real, área útil, eventuais cortes, contraste renderizado e passagem física entre telas não foram observados**.
- Coordenadas Net3 são de desenho: sem CRS, OSM, ruas ou escala em km inferida. A extensão 65,7 km vem dos comprimentos hidráulicos, não da distância em pixels. Não se recomenda fabricar georreferenciamento para imitar a referência.

## 5. Achados de código, por impacto

### A1 — Alta: ausência de material pode reduzir a prioridade preventiva

- **Local:** `implement/src/services/priority_service.py:65–85`, `evaluate`; teste existente `test_priority_incomplete.py:test_omitir_dado_nunca_reduz_o_indice`.
- **Condição:** um ativo tem material mais frágil que o P75 dos outros observados; depois seu material fica ausente.
- **Esperado:** ausência não deve produzir rebaixamento indevido, conforme CA-009/DEC-008 e a garantia declarada em T07-07.
- **Observado/reproduzido:** fixture explícita com 5 Pipes, P em ferro fundido e outros em PEAD, todos idade 60, pressão 50 e um rompimento: P passa de **0,600 / alta** para **0,525 / media** ao ocultar apenas seu material. A imputação P75 +0,05 não cobre a perda do fator conhecido. `probes.py`, saída `MISSING_MATERIAL`.
- **Consequência:** um cadastro pior pode afastar um trecho do próximo ciclo de inspeção. **Gera resultado incorreto; bloqueia o aceite da regra F07, embora não impeça abrir o mapa.**
- **Correção recomendada:** definir uma regra conservadora que cumpra a invariância aprovada e explicite seus limites. Adicionar casos adversariais de fator originalmente desfavorável e diferentes distribuições; não concluir a regra universal pelo único caso favorável hoje testado. Reabrir T07-07 e ajustar T07-02, sem mudar pesos/semântica silenciosamente.

### A2 — Alta: inspeção inconclusiva vira evidência de zero falhas

- **Local:** `implement/src/services/priority_service.py:114`, `_observe`, ramo `if records`.
- **Condição:** existe inspeção/intervenção, mas não há cobertura histórica que permita afirmar ausência de falhas; nenhum evento de rompimento/vazamento na lista.
- **Esperado:** distinguir “não há falhas registradas em período conhecido” de “não há informação suficiente”. Uma inspeção inconclusiva não estabelece série histórica completa.
- **Observado/reproduzido:** sem histórico P tem **0,650**, fator Histórico ausente; com somente uma inspeção `inconclusivo`, passa a **0,450**, fator Histórico **0,0**. `probes.py`, `NO_HISTORY` e `INCONCLUSIVE_INSPECTION_ONLY`. O código nem examina o resultado da inspeção para essa inferência.
- **Consequência:** acrescentar evidência inconclusiva pode baixar a prioridade artificialmente. **Gera resultado incorreto de apoio à decisão.**
- **Correção:** preservar ausência até existir contrato explícito de janela/cobertura; contabilizar eventos conhecidos sem interpretar qualquer registro como prova de histórico completo. Cobrir inspeção inconclusiva e manutenção preventiva isoladas em T07-02/07.

### A3 — Média: classificação de qualidade compara com valor fora do contrato

- **Local:** `implement/src/services/priority_service.py:41`, `_uncertainty`; `domain/models.py:QualidadeCadastro`; fixture `test_priority_incomplete.py:asset`.
- **Condição:** cadastro com todos os fatores, material de origem `cadastro` e `qualidade_cadastro='completo'`, valor válido no domínio.
- **Esperado:** poder classificar baixa incerteza quando todas as condições técnicas forem atendidas.
- **Observado/reproduzido:** retorna **media** porque compara qualidade com **`'cadastro'`**, fora do enum `completo/parcial/estimado/desconhecido`. A fixture de teste usa esse valor inválido e obtém baixa. `probes.py:CANONICAL_COMPLETE_UNCERTAINTY`.
- **Consequência:** classificação incompatível com consumidores canônicos. Nos mocks atuais, `estimado/parcial` legitimamente já não justificam baixa; o erro se manifesta na evolução para dados completos. **Integridade de contrato/manutenção, não bloqueio da demo sintética.**
- **Correção:** usar o enum aprovado e fixtures válidas; validar entrada/DTO sem alterar contratos silenciosamente.

### A4 — Média: monitoramento depende de existir dataset complementar visível

- **Local:** `implement/src/ui/app.py:257`, `main`; `network_query.py:datasets`.
- **Condição:** referência e replay possuem resultados hidráulicos liberados, mas mocks não foram importados ou nenhum registro complementar está temporalmente visível.
- **Esperado para uma consulta degradada:** permitir hidráulica e traçado, indicando cadastro ausente.
- **Observado por inspeção estática:** `datasets` só lista registros complementares visíveis; lista vazia causa retorno antes da consulta/mapa. Não foi executada contraprova adicional no navegador. É **dependência de fluxo confirmada no código**, não falha do caminho documentado, que importa mocks.
- **Consequência:** operador perde acesso à hidráulica disponível por falta de cadastro auxiliar. **Integração parcial**, contornável pelo preparo completo.
- **Correção:** T02-02/T03-01 aceitar contexto sem dataset, com consulta hidráulica e ausências explícitas; validar replay sem cadastro e anterior ao conhecimento complementar.

### A5 — Média: resultado de cenário não sobrevive à sessão e não usa contrato canônico

- **Local:** `scenario_entry.py:execute/open_scenario`, `scenario_service.py:run_scenario`, DEC-024.
- **Condição:** recarregar/encerrar sessão ou abrir nova origem; desejar recuperar uma execução para demonstração posterior.
- **Esperado no requisito integral:** cenário/resultados identificados e reproduzíveis com versões persistentes.
- **Observado:** cálculo é real e a origem é fixada corretamente, mas resultado está em `session_state`, `open_scenario` limpa o anterior, e não há gravação de `Cenario`/`ResultadoSimulacao`. A DEC-024 declara a limitação.
- **Consequência:** não é possível recuperar uma execução encerrada pela aplicação. **Lacuna conhecida do requisito integral, não regressão nem quebra do isolamento aprovado no recorte.**
- **Correção:** T05-01/03/11 definir registro durável de origem/parâmetros/resultados; resolver enum de alteração para bomba com o PO, mantendo a referência imutável.

### A6 — Média: execução pesada síncrona sem limite de tempo próprio

- **Local:** `scenario_entry.py:execute`; `simulation/scenario_runner.py:_run`.
- **Condição:** motor travado, execução anormalmente lenta ou várias sessões simulando.
- **Esperado:** falha/timeout controlado e UI que permita acompanhamento.
- **Observado:** horizonte e parâmetros são limitados, erros EPANET são tratados, arquivos são temporários, porém `run_sim` roda no callback sem subprocesso com deadline/cancelamento. **Risco por inspeção estática; nenhum travamento ou sobrecarga foi reproduzido.**
- **Consequência:** sessão pode ficar aguardando indefinidamente. **Melhoria de robustez local; não bloqueou os cenários testados.**
- **Correção:** implementar limite de duração e estado de execução; fila pesada somente se justificada. Não importar automaticamente a infraestrutura da outra branch sem conciliar contratos.

### A7 — Média: estados documentais contraditórios induzem roteiro errado

- **Locais:** `README.md` estado de 2026-11-07 e pendências após quadro de 2026-11-08; `docs/testing.md`; `docs/requirements.md` RF-005/013; `contracts/integracao-mocks.md` último parágrafo; `docs/specs/README.md`; tasks F02.
- **Condição:** alguém prepara a demo apenas pelo índice/requisitos/guias.
- **Esperado:** documentação da versão executável distingue implementação parcial, ausência e evidência.
- **Observado:** “Tela 2 somente especificada” convive com T05-08–12 concluídas e código executável; índice afirma F07 não implementada e recomenda iniciar T01-01 já concluída; guia SQL descreve apenas 001/002 onde o registry aplica 003; linha T02-07 tem estados/células conflitantes; CA-016/T06-08 não tem task correspondente na tabela F06. RF-012/013 e CA-019/020 são reutilizados em catálogos diferentes, conflito já reconhecido na documentação.
- **Consequência:** implementação existente pode ser descartada ou uma feature incompleta declarada pronta. **Manutenção/governança e risco de demonstração.**
- **Correção:** sincronizar documentos com branch/commit e recortes, fechar colisões por decisão rastreável, não renumerar contratos nesta auditoria.

### A8 — Média: linguagem de 12 meses não tem sustentação temporal na heurística

- **Local:** `priority_service.py:_assessment`, campo `propensao_falha_12m`; `maintenance_prioritizer.py:render`, “propensão relativa em 12 meses”.
- **Condição:** interpretar o ranking como prognóstico temporal.
- **Esperado:** indicar apenas um índice heurístico enquanto PND-011 estiver aberta.
- **Observado:** pesos são declarados, sem treino, target, taxa de evento ou avaliação temporal; a saída preenche campo de propensão/horizonte 12 meses. UI e DEC-025 avisam que não é modelo treinado/probabilidade calibrada, reduzindo o risco, mas o horizonte não é estimado pelo algoritmo.
- **Consequência:** possível interpretação comercial equivocada. **Limitação semântica de contrato, não demonstração de modelo preditivo.**
- **Correção:** ratificar DEC-025 e ajustar apresentação/DTO para distinguir índice de atenção de previsão; não preencher uma futura API preditiva com esse valor sem origem/método explícitos.

### Resultados positivos e riscos não confirmados

Não foram encontradas evidências, nos fluxos executados, de sobrescrita da Net3/monitoramento por cenários, acesso futuro pelo leitor, duplicação por worker concorrente ou persistência parcial após falha transacional de importação. Testes exercitaram essas condições em PostgreSQL real. A UI trata falha de banco com mensagem sem expor SQL/credenciais; `theme.py` escapa conteúdo textual interpolado em HTML. O cliente remove `PGPASSWORD` do ambiente filho e usa pgpass; a conexão de produto restringe host, porta e banco locais. `pip check` não encontrou dependências quebradas. Isso não equivale a auditoria completa de vulnerabilidades ou à validação do mecanismo de autenticação do cluster habitual nesta execução.

## 6. Validações executadas

Evidências novas estão em `docs/auditoria-2026-11-09/`. Logs antigos de `implement/reports` foram usados como histórico, não apresentados como novas execuções.

| Verificação / comando | Resultado e alcance |
|---|---|
| `git status --short`, `git branch --show-current`, `git rev-parse HEAD`, `git branch -avv`, `git log --all`, `git merge-base` | Estado inicial limpo, versão/linhas de trabalho identificadas; sem checkout/merge/fetch |
| `.\.venv\Scripts\python.exe -m pip check` | ✅ `No broken requirements found.`; executado com acesso ao Python base autorizado |
| `$env:PYTHONPATH='implement'; .\.venv\Scripts\python.exe -B -m unittest discover -s implement/tests -v` | ✅ 90 descobertos, 67 aprovados e 23 ignorados por opt-in. **Não** é evidência de 90 integrações aprovadas |
| `.\.venv\Scripts\python.exe -B docs/auditoria-2026-11-09/run_isolated.py` | ✅ 90 testes, zero falhas/erros/ignorados com PostgreSQL real e UTC; log `validacao-final.txt`. Redireciona apenas conexões sem runtime explícito à porta 55433; fixtures de testes do cliente continuam próprias |
| Bootstrap/import/reapply dentro do harness | ✅ schema 3 novo; importou 169 amostras, 16.393 linhas nodais e 20.111 de ligações; reaplicação `already_applied=true`. Os testes reimportaram e verificaram idempotência/rollback de referência e mocks |
| `test_replay_postgres` | ✅ 11 testes: conclusão/pausa/reinício, acesso futuro, velocidades, idempotência, rollback e interrupção real de conexão, fila e concorrência |
| `test_mock_integration` com opt-in | ✅ 4 testes do adaptador + 11 PostgreSQL/AppTest: 168 registros, datas/órfãos/conflitos, fatos futuros, 101/109 mapa/lista/detalhe/retorno, ausência de leitura, snapshot fixo, KPIs/banner e ranking |
| `test_scenario_from_monitoring` | ✅ 12 testes de serviço/motor + 1 PostgreSQL/AppTest. Bomba 10, vazamento, controles proibidos, limites e divergência bloqueados; origem preservada de amostra 5 enquanto replay avança a 7; retorno carrega 7 apenas após refresh |
| Contraprovas `.\.venv\Scripts\python.exe -B docs/auditoria-2026-11-09/probes.py` | ❌ Regra F07: A1/A2/A3 reproduzidos; fonte dos casos é fixture sintética explícita, não cadastro do usuário. `probes-final.txt` também registra conexão habitual recusada e mensagem de erro da UI |
| `.\.venv\Scripts\python.exe -B -m streamlit run implement/src/ui/app.py --server.headless=true --server.address=127.0.0.1 --server.port=8507 --browser.gatherUsageStats=false` | ✅ Servidor iniciou. `Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8507/_stcore/health` → `ok`. Isso não comprova carregamento dos dados |
| Entrada AppTest com runtime habitual, sem monkeypatch de conexão | ⚠️ Banco `55432` recusou conexão; UI exibiu mensagem controlada; zero exceções não tratadas. Nenhuma escrita no banco habitual |
| Comparação visual | ⚠️ Print inspecionado; estrutura conferida no código. Navegador e vídeos sem validação executada |
| `git diff --check` e status final | ✅ Sem erro de whitespace nas alterações rastreadas; nenhum arquivo de produto modificado. Evidências não rastreadas listadas no encerramento |

### Tentativas e falhas de preparação da própria auditoria

1. Sandbox: venv retornou `No Python at ...Python312...` e runtime teve acesso negado; fora do sandbox, os mesmos componentes funcionaram. Não se concluiu que Python estivesse ausente.
2. Primeiro harness: PostgreSQL iniciou, mas herança de pipes no Windows bloqueou o retorno do lançador. Só o cluster efêmero 55433 foi encerrado; o helper foi corrigido para usar arquivo na saída do pg_ctl.
3. Primeiro cluster com testes: 89 aprovações/1 falha, porque o cluster novo herdou fuso -03 e o teste de KPIs esperava UTC (`31/10 21:00` versus `01/11 00:00 UTC`). UTC é pré-requisito documentado; a repetição corrigiu **o ambiente de auditoria**, não o produto.
4. A saída de progresso de unittest/Streamlit em stderr foi tratada pelo PowerShell como `NativeCommandError`, inclusive em uma execução com `OK`. O harness final unifica os streams e confirma o código de saída. Os logs intermediários foram preservados para não ocultar essas tentativas.

O harness encerra e remove seu próprio cluster temporário em `finally`; nenhum runtime/pgpass do usuário é editado. Não executamos os verificadores históricos que escrevem no banco habitual, nem repetimos sua prova de aproximadamente 61 segundos de relógio real. O backend temporal foi verificado nesta revisão com relógios injetados e SQL real; as provas de relógio real de `implement/data/environment` continuam **históricas**.

### Fluxos críticos ainda a executar

- Chrome real: clicar no interior das linhas 101 e 109, conferir IDs/valores versus lista, abrir “Ver mais opções”, voltar e confirmar destaque.
- Tela 2 real no navegador: originar em amostra identificada, executar, inspecionar referência/alternativa no mesmo horizonte e retornar durante avanço do worker.
- Replay com processo `serve` em tempo real e UI: liberar ao menos duas amostras, pausar/retomar e medir a cadência sem relógio injetado nesta versão/ambiente de demonstração.
- Vídeos: reproduzir cada arquivo e registrar timestamps pertinentes ao mapa, ficha e transição de telas; confrontar com captura atual.
- Instalação limpa e recuperação de execução: venv novo, instalação pinada, cluster novo com autenticação real e roteiro integral. Não substituir por “pip check” do venv já existente.

## 7. Tasks para concluir o MVP local

Há dois marcos diferentes: **demo local do recorte atual** e **MVP integral aprovado**. Não é necessário implementar GIS de concessionária, VPS ou LLM para demonstrar a Net3; também não é correto declarar sensores/laudos/modelo treinado prontos porque existe a demo reduzida. Não se propõe mudar esse escopo sem decisão do PO.

| Ordem / IDs reaproveitados | Tipo / ação concreta | Componente / dependência | Critério verificável |
|---|---|---|---|
| 1. T07-02 + T07-07 | **Corrigir A1/A2**, reabrir aceite de invariância; revisar A3 com fixtures válidas | `priority_service.py`, testes; CA-009 e semântica aprovada | Contraprovas desta auditoria passam sem rebaixamento por ausência/inconclusivo; cadastro completo usa enum válido; ranking de 117 ativos continua explicável |
| 2. DEC-023/024/025; coordenação | **Decidir/ratificar** o recorte e a branch canônica; registrar o destino da linha `mvp-aquagraph` | Documentação e PO; sem merge automático | Um commit-alvo de entrega e um roteiro único identificados; distinguir funcionalidades reais de vitrine; não colidir IDs entre linhas |
| 3. PND-017/018, TNET3-04/05, T01-10 | **Validar** inicialização limpa/retomada em ambiente de teste próprio e gerar checklist operacional | Python, PostgreSQL UTC, schema 3, preparo demo, serve | Preparar duas vezes sem duplicar referência/mocks; replay novo pausa/retoma; servidor sobe e dados aparecem; credenciais ficam fora do Git |
| 4. T02-08/09 + T03-07 | **Validar fisicamente** mapa/lista/ficha/detalhe e referências visuais | UI e navegador; após dados preparados | Capturas e percurso 101/109 com valores iguais na mesma amostra; retorno preserva seleção; textos legíveis; vídeos citados por instante |
| 5. T05-08–12 | **Validar fisicamente** simulação/retorno; manter conclusão automatizada no recorte | Tela 2, WNTR, worker em paralelo | Origem fica fixa enquanto cursor avança; dois cenários no mesmo horizonte; cálculo não altera tabelas/cursor; retorno só atualiza por ação |
| 6. T02-02/T03-01 | **Implementar** consulta degradada sem mocks (A4) | `datasets/snapshot/app`, depois de definir contexto opcional | Replay hidráulico sem cadastro abre mapa/lista; material/histórico ausentes são explícitos; zero dado futuro |
| 7. T01-04/06/07/08/10 | **Concluir no escopo acordado** integração e relatório multifonte; manter recorte auxiliar reconhecido | Adaptadores/serviços/SQL | Fontes demonstrativas aprovadas entram com IDs, datas/unidades, órfãos e conflitos; repetir/falhar não corrompe; não exigir classe nominal se serviço equivalente satisfizer contrato |
| 8. T01-02/03; T02-03–07; T03-04/06 | **Implementar** dados GIS/SCADA demonstrativos e frescor/timeline quando exigidos no aceite integral | Adapters e consulta; não inventar CRS da Net3 | Leitura antiga preserva valor/origem e ganha rótulo desatualizada; sensor sem comunicação aparece; sem CRS mantém desenho esquemático |
| 9. T04-01/02/04/05/06 | **Implementar** ocorrência, evidências, hipóteses e navegação contextual | Domínio/consulta/UI; F01 e F05 existentes | Caso de hipóteses indistinguíveis mostra limitação CA-007; transfere ID/hipóteses/trechos para simulador; não confunde banner com diagnóstico |
| 10. T05-01–07/11 | **Completar ou delimitar** contrato/persistência, intervenções restantes e estado pendente (A5/A6) | Cenários/resultado e UI; enum bomba depende de governança | Recuperar execução após nova sessão com rede/origem/parâmetros/versão; limite de tempo/falha controlados; pendente sem zeros; ilustrativo só se mantido como requisito |
| 11. T06-01–06; CA-016 | **Implementar** avaliação de medição/sensor virtual | Motor observabilidade/UI; depende de cenários comparáveis | Nó de baixo ganho retorna `sem_ganho=true` com ruído/limiar/justificativa; inserir sensor não altera física; cadastrar task de CA-016 hoje sem T06-08 correspondente |
| 12. T10-01–07 | **Implementar e validar** baseline/detecção/localização experimental | Dados por evento, análise e UI; depende de F04/F05 | Inferência só com dados disponíveis; split por evento sem leakage; múltiplos candidatos/insuficiência e métricas versus baseline; sem alegar confirmação de vazamento |
| 13. T08-01–07 | **Implementar** laudo, máquina de estados e feedback | Persistência/serviço/UI; depende de F04 | Inconclusivo mantém ocorrência em investigação, grava laudo append-only e sugere método alternativo; histórico reflete registro; ciclo E2E executável |
| 14. PND-011 + T07-01/08; T07-06 | **Decidir base elegível e implementar** modelo treinado ou ratificar recorte heurístico; sensibilidade | Dados/ML/governança | Evidência de janela observada, falha definida, split temporal e explicação; se não houver base, declarar impedimento e não prometer previsão em 12 meses; dependência nova somente aprovada/pinada |
| 15. T01–T10, RF/CA; A7/A8 | **Sincronizar documentação** após as correções e decisões | Índice/specs/requisitos/testing/README/contratos | Cada status cita implementação e evidência atual; T01-01 não aparece como próximo trabalho; Tela 2/F07 não aparecem ausentes; IDs duplicados têm migração de referências aprovada |

T09-01–06/CA-018 são **incremento posterior**, conforme F09. Registre separadamente integração real Ollama, contexto, ferramentas autorizadas, falha segura e testes de injeção; a inexistência do chat não bloqueia mapas/simulações. Modelo preditivo F07 e F10 não têm dispensa automaticamente aprovada: sua falta deve aparecer no aceite ou numa decisão explícita de recorte, não ser ocultada como “futuro” por conveniência.

### Reconciliação de tasks e aprovação

- **Já operam, mas aparecem pendentes:** T05-08–12 e componentes de T05-04/05/06; T07-02–05 e ranking integrado, apesar do índice/requisitos antigos. Não há motivo para reimplementar esses fluxos do zero.
- **Concluída com garantia excessiva:** T07-07 passa no cenário T-015, mas o teste com nome “omitir dado nunca reduz” não cobre fatores desfavoráveis; A1 refuta a generalização. Reabrir o aceite específico, sem apagar a evidência do cenário que realmente passa.
- **Concluídas apenas no recorte:** T02-08/09 e T03-07 comprovam AppTest, não clique físico; T05-12 comprova isolamento automatizado, não persistência entre sessões.
- **Definição não é aprovação de entrega:** specs “Aprovada para Execução” não tornam F06/F08/F09/F10 implementadas. DEC-023/024/025 provisórias não ratificam substituir o modelo treinado ou encerrar o MVP integral.
- **Ainda ambíguo:** precedência entre documentos antigos, catálogos RF/CA repetidos e as decisões divergentes da branch alternativa; ação ilustrativa versus cálculo real na Tela 2; alcance do aceite reduzido. Resolver com registro único do PO, não com alteração silenciosa durante a auditoria.

## 8. Roteiro da demonstração local

### A. Cópia e ambiente

Use uma cópia do repositório no **commit/branch identificados na seção 2**. Uma cópia da `main` atual local terá outro conjunto de funcionalidades. Não copiar `.venv` como ambiente portátil.

```powershell
# Na raiz da cópia, Python 3.12 previamente instalado:
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

Criação/instalação limpa são instruções de preparação **não reexecutadas nesta auditoria**; `pip check` no venv existente foi confirmado. Há 45 pins em requirements; documentação que ainda menciona 44 precisa ser atualizada. Não instalar pacotes extras para conseguir abrir a UI.

### B. PostgreSQL e schema

```powershell
Set-Location implement
# Somente em máquina sem instância preparada; não usar para substituir dados existentes:
.\tools\setup_postgres_dev.ps1
# Para instância existente:
.\tools\postgres_dev.ps1 -Action Start
.\tools\postgres_dev.ps1 -Action Status
.\tools\postgres_dev.ps1 -Action Check
..\.venv\Scripts\python.exe -B tools/replay_db.py apply
..\.venv\Scripts\python.exe -B tools/replay_db.py import data/prepared/net3/reference-v1
```

**Bloqueio encontrado no ambiente habitual:** Start é necessário porque a porta 55432 recusou conexão. Os scripts de setup/start/check não foram executados contra os dados do usuário. Resultado esperado: PostgreSQL 17.11 em loopback, banco `aquagraph_dev`, UTF8/UTC, runtime/pgpass privados, schema **3**. As funções `bootstrap`, import e reapply foram confirmadas em cluster isolado; não confundir isso com instalação limpa completa ou autenticação do cluster habitual.

Não é preciso recalcular a preparação para a demo: os CSVs versionados têm hashes verificados. Para uma preparação nova, o comando existente exige diretório novo, cenário e timezone, por exemplo `tools/prepare_net3.py --output <diretorio-novo> --scenario-id <id> --simulated-start 2026-11-01T00:00:00+00:00`. A função subjacente foi exercitada pelos testes; não sobrescrever `reference-v1`.

### C. Preparar demo pausada e abrir a UI

```powershell
# Ainda em implement; escolher ID novo para cada nova reprodução:
..\.venv\Scripts\python.exe -B tools/prepare_integration_demo.py net3-demo-revisao-01
..\.venv\Scripts\python.exe -B -m streamlit run src/ui/app.py --server.headless=true --server.address=127.0.0.1 --server.port=8501 --browser.gatherUsageStats=false
```

O helper chama os importadores já validados, cria/start/pausa e imprime replay/dataset. Não foi executado diretamente no banco habitual pela auditoria; seus componentes foram executados no cluster de teste. Resultado esperado: cursor 0, 117 atributos, 15 eventos, 15 inspeções, 15 intervenções e 6 sensores de inventário. Reexecutar com o mesmo ID de replay é recusado; não apagar replays para contornar.

Abrir `http://127.0.0.1:8501`. Em **Opções técnicas da demonstração**, selecionar `net3-demo-revisao-01`: o padrão automático só escolhe o ID especial `net3-integracao-mocks-v1`, quando ele existe. Dataset versionado deve vir primeiro. O servidor em porta 8507 foi o equivalente confirmado nesta auditoria, para não disputar a porta de uso normal.

### D. Consulta e continuidade

1. Selecionar 101 por lista: ver “Desconhecido” e hidráulica da amostra 0. Abrir “Ver mais opções”, inspecionar modelo/cadastro/hidráulica/histórico e voltar.
2. Selecionar 109: conferir vazão negativa e os nós 103/109, não os de 101. Repetir seleção pela linha do mapa; destaque, lista e ficha devem concordar.
3. Mostrar origem mock/simulado e aviso de esquema sem georreferenciamento. Não apresentar a rede como cidade real.
4. Abrir **Simular intervenção a partir deste instante**. Antes do cálculo, resultado permanece pendente. Bomba 10 desligada a partir de 0 h e horizonte 6 h é um caso suportado; bomba 335 é recusada com motivo. Executar e comparar P/Q/ΔP/ΔQ no mesmo instante das duas execuções. Alternativa de vazamento somente em trecho elegível, por exemplo 109; não usar 330 como caso positivo.
5. Voltar ao monitoramento: seleção, reprodução e snapshot ficam preservados. A prova automatizada equivalente passou; percurso físico permanece item de homologação.
6. Apresentar F07 apenas como heurística. **Bloqueio de aceite conhecido:** corrigir A1/A2 antes de usar o ranking como recomendação confiável. Não mostrar o índice como probabilidade de rompimento em 12 meses.

### E. Avanço temporal

Em outro terminal na pasta `implement`:

```powershell
..\.venv\Scripts\python.exe -B tools/replay_db.py control net3-demo-revisao-01 resume
..\.venv\Scripts\python.exe -B tools/replay_db.py serve --replay-id net3-demo-revisao-01
```

Após aproximadamente 60 segundos ativos, uma nova amostra deve estar liberada. Na UI, clicar **Atualizar consulta**. Sem isso, ela mantém o instante anterior deliberadamente. O banner descritivo requer ao menos duas amostras; a amostra 5 tem caso de queda testado, mas não representa vazamento injetado. Não acelerar alterando datas ou dados do banco do usuário.

```powershell
# Em terceiro terminal, consultar sem avançar e depois congelar:
..\.venv\Scripts\python.exe -B tools/replay_db.py read net3-demo-revisao-01
..\.venv\Scripts\python.exe -B tools/replay_db.py control net3-demo-revisao-01 pause
```

Pausar antes de Ctrl+C no `serve`. Não usar `start` em replay já iniciado nem supor que fechar a aba pausa o tempo. A interface não oferece controle de relógio. Esse roteiro CLI é documentado e seus serviços passaram nos testes; a espera de 60 segundos com processo autônomo e navegador precisa ser repetida no ensaio de demonstração.

### F. Verificação isolada e encerramento

Para repetir a evidência desta auditoria sem gravar no cluster habitual, na raiz:

```powershell
.\.venv\Scripts\python.exe -B docs/auditoria-2026-11-09/run_isolated.py
.\.venv\Scripts\python.exe -B docs/auditoria-2026-11-09/probes.py
```

Pré-requisitos do harness: binários/runtime locais existentes e porta 55433 livre. Ele cria cluster temporário, aplica schema/import, executa a suíte opt-in, encerra e remove apenas esse cluster. Os probes fazem somente leitura do banco habitual e usam fixtures sintéticas para F07. Sem esses binários, executar somente a suíte sem opt-in não comprova integração.

Encerrar Streamlit com Ctrl+C. Parar o banco habitual apenas se ele tiver sido iniciado para o ensaio e não houver outro uso; esta auditoria preservou seu estado. Não foi criado commit.

### Trabalho posterior externo

VPS/AWS, domínio/TLS, Tailscale, disponibilidade pública, backup/restauração e capacidade do Ollama pertencem a um marco separado (PND-012–014/DEC-013). Não foram acessados nem alterados e não são condição para demonstrar a Net3 localmente. As escolhas SQLAlchemy/Alembic da outra branch e Docker/proxy do plano não devem ser tratadas como componentes desta execução.

## Registro obrigatório de entrega da auditoria

### Tarefas Concluídas

- Revisão técnica solicitada pelo PO, sem ID pré-existente atribuído. Avaliados T01–T10, TNET3 e PND citados no inventário; nenhuma task de implementação foi encerrada por esta auditoria.
- Identificação de versão, reconstrução do fluxo, testes isolados, contraprovas, inventário, plano e roteiro entregues neste relatório.

### Arquivos Alterados

Base absoluta de todos os arquivos abaixo: `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\`.

- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\RELATORIO_REVISAO_TECNICA_AQUAGRAPH.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\auditoria-2026-11-09\run_isolated.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\auditoria-2026-11-09\probes.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\auditoria-2026-11-09\testes-isolados.log` (tentativa inicial; ignorado pela regra `*.log`)
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\auditoria-2026-11-09\testes-isolados.txt` (tentativa sem UTC)
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\auditoria-2026-11-09\testes-isolados-utc.txt` (90 OK, stderr interpretado pelo PowerShell)
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\auditoria-2026-11-09\validacao-final.txt`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\auditoria-2026-11-09\probes.txt` (primeira contraprova)
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\auditoria-2026-11-09\probes-final.txt`

### Critérios Verificados e Evidências

Versão, cobertura e inventário: seções 2–4. Critérios funcionais e contraprovas: seções 5–6 e logs associados. Todas as features do catálogo F01–F10 aparecem no inventário; F11/vitrine foi separada por branch. Cada lacuna relevante tem ação na seção 7 ou justificativa de pós-MVP/limitação de execução.

### Testes Executados e Resultado

Comandos e saídas relevantes estão na seção 6. Suíte oficial: 90 OK no ambiente isolado UTC. Contraprovas F07: defeitos reproduzidos. Isso não encerra homologação física nem os critérios sem implementação.

### Limitações e Pendências

Navegador/vídeos, instalação limpa, operação do cluster habitual, relógio real deste ensaio e features ausentes permanecem explicitados. Nenhum resultado ilustrativo foi usado como modelo treinado ou validação operacional.

### Mudanças de Contrato ou Decisões Necessárias

Nenhum contrato alterado. Decisões necessárias: ratificação do recorte DEC-023/024/025, semântica conservadora de F07, contrato canônico de bomba/cenário persistido, colisões de RF/CA e destino das branches divergentes. Código e dados existentes preservados.

### Conferência final do Git e dos processos

`git diff --name-only` permaneceu vazio e HEAD permaneceu `d4aa9de3d54c91f7603cd607b2dcd3418a5c1e37`. O status final listou somente este relatório e os sete arquivos não ignorados de `docs/auditoria-2026-11-09` enumerados acima; o log inicial aparece apenas com `--ignored`. Nenhum arquivo rastreado preexistente foi modificado. A execução final da suíte terminou com código **0**, `Ran 90 tests in 53.317s`, `OK`. O servidor Streamlit iniciado para a revisão foi encerrado; os clusters efêmeros foram encerrados pelo harness. Não houve commit.
