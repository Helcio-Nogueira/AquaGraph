# AquaGraph — Registro de Decisões de Arquitetura e Produto (ADRs)

| Campo | Valor |
|---|---|
| **Projeto** | AquaGraph |
| **Responsável** | Helcio Nogueira |
| **Metodologia** | SDD — Spec-Driven Development |
| **Status** | Ativo |

---

## 1. Visão Geral do Registro

Este documento consolida as decisões estruturais, metodológicas e tecnológicas do projeto AquaGraph, distinguindo rigorosamente:
- **Decisão Aceita:** Aprovada e orientadora da implementação.
- **Proposta Técnica:** Sugestão técnica simples e reversível elaborada para viabilizar o avanço sem bloquear o desenvolvimento.
- **Decisão Pendente:** Depende de validação exclusiva do Product Owner (Helcio Nogueira).
- **Hipótese Provisória:** Premissa de trabalho documentada a ser confrontada com o campo.

---

## 2. Registro de Decisões

### DEC-001: Adoção da Metodologia SDD (Spec-Driven Development)
- **Status:** Aceita
- **Responsável:** Helcio Nogueira
- **Data:** 2026-10-29
- **Contexto:** Necessidade de garantir previsibilidade, rastreabilidade e governança sobre agentes de implementação para a fase final do Desafio SONDA 2026.
- **Decisão:** Todo trabalho de implementação deve ser antecedido por especificação detalhada (`spec.md`, `plan.md`, `tasks.md`), contratos de dados estáveis e critérios de aceite verificáveis no formato Dado/Quando/Então.
- **Consequências:** Nenhuma linha de código de produção é escrita sem especificação aprovada. Entregas devem cumprir o formato obrigatório do `AGENTS.md`.

### DEC-002: Linguagem e Ambiente de Execução da Camada Analítica
- **Status:** Aceita
- **Responsável:** Helcio Nogueira
- **Data:** 2026-10-29
- **Contexto:** Necessidade de manipular malhas de grafos, simulação hidráulica e tratamento de séries temporais com ferramentas de alta maturidade científica.
- **Decisão:** Python 3.12 executado em ambiente virtual (`.venv`).
- **Consequências:** Stack fixada com `numpy==2.5.4`, `pandas==3.1.0`, `scipy==1.18.1`, `networkx==3.7`, `matplotlib==3.11.2`. Nenhuma dependência adicional pode ser incluída sem justificativa escrita prévia.

### DEC-003: Motor de Modelagem e Simulação Hidráulica
- **Status:** Aceita
- **Responsável:** Helcio Nogueira
- **Data:** 2026-10-29
- **Contexto:** Suporte à execução de cálculos hidráulicos em redes pressurizadas e modelagem de componentes de saneamento.
- **Decisão:** Adoção do pacote `WNTR==1.5.0` (Water Network Tool for Resilience), que encapsula o motor EPANET nativo em C.
- **Consequências:** No MVP, o `WNTRSimulationAdapter` prepara uma base fixa de resultados hidráulicos da Net3 quando o artefato `.inp` estiver disponível. A Tela 1 consulta uma reprodução temporal determinística desses resultados; a Tela 2 executa cenários alternativos sob solicitação, sempre isolados da reprodução operacional. Mock data complementar e resultados meramente ilustrativos devem ser identificados separadamente.

### DEC-004: Estilo Arquitetural — Monólito Modular em Camadas
- **Status:** Proposta Técnica (Reversível)
- **Responsável:** Equipe Técnica
- **Data:** 2026-10-29
- **Contexto:** Avaliação da infraestrutura de execução para o MVP.
- **Decisão:** Adoção de arquitetura monolítica modular simples em processo único. Ficam expressamente descartados microsserviços, mensageria distribuída (Kafka/RabbitMQ) e banco de dados em cluster nesta etapa.
- **Justificativa:** O problema central no MVP é a integração semântica e a clareza das decisões operacionais. Adicionar complexidade distribuída consumiria tempo sem agregar valor ao operador.
- **Atualização:** A DEC-013 substitui esta restrição apenas quanto à implantação externa planejada: os componentes operacionais podem ser containers separados para disponibilidade e processamento persistente, enquanto o código e os limites de domínio continuam monolíticos/modulares. Não são introduzidos microsserviços de domínio.

### DEC-005: Framework de Interface de Usuário (Frontend)
- **Status:** Aceita
- **Responsável:** Helcio Nogueira
- **Data:** 2026-10-29
- **Contexto:** Definição da stack tecnológica da Camada 6 (Interface AquaGraph) para suportar as duas telas operacionais (*Monitoramento/Diagnóstico* e *Simulação/Planejamento*).
- **Decisão:** Adoção de **Web App em Python com Streamlit** (Opção A aprovada pelo Product Owner).
- **Justificativa:** Maximiza a velocidade de entrega do MVP, unifica 100% da stack em Python 3.12 (eliminando overhead de toolchain Node.js/TypeScript), facilita a integração direta em memória com os serviços de aplicação e permite demonstrar mapas e gráficos interativos no navegador.
- **Consequências:** A implementação da interface será concentrada em `src/ui/` utilizando Streamlit e componentes de visualização geográfica compatíveis (ex.: Folium / Pydeck / Plotly).

### DEC-006: Estratégia de Persistência no MVP
- **Status:** Proposta Técnica (Reversível)
- **Responsável:** Equipe Técnica
- **Data:** 2026-10-29
- **Contexto:** Armazenamento das entidades e resultados na Etapa A.
- **Decisão:** Utilização de `DataStore` em memória com carga/salvamento em arquivos estruturados JSON e GeoJSON.
- **Justificativa:** Dispensa setup de SGDB, simplifica o reset de cenários em demonstrações e facilita versionamento dos mocks no Git. A transição para SQLite ou PostgreSQL nas Etapas B/C será transparente por trás da interface de persistência.
- **Consequências:** Persistência leve e portátil para o MVP.

### DEC-007: Sistema Geodésico de Referência (CRS)
- **Status:** Proposta Técnica (Reversível)
- **Responsável:** Equipe Técnica
- **Data:** 2026-10-29
- **Contexto:** Unificação de coordenadas geográficas de diferentes cadastros GIS.
- **Decisão:** Armazenamento interno padronizado em WGS84 (`EPSG:4326`) em formato GeoJSON. Projeções métricas locais (como SIRGAS 2000 UTM) serão utilizadas apenas em funções de cálculo de distâncias físicas quando necessário.

### DEC-008: Modelo Preditivo de Aprendizado de Máquina para Priorização Preventiva
- **Status:** Aceita
- **Responsável:** Helcio Nogueira
- **Data:** 2026-10-29
- **Contexto:** Definição da abordagem analítica da Camada 4-C (Motor de Risco de Falhas) para ordenação preventiva de tubulações e previsão de propensão a falhas.
- **Decisão:** Adoção da **Opção C: Modelo Preditivo de Aprendizado de Máquina (Machine Learning / Random Forest e Análise de Sobrevivência)**, aprovada pelo Product Owner Helcio Nogueira.
- **Definições Metodológicas Obrigatórias:**
  1. **Evento de Falha:** Rompimento estrutural ou vazamento significativo com necessidade de abertura de vala e intervenção de reparo/substituição registrada em histórico.
  2. **Horizonte Temporal:** Previsão de probabilidade/propensão de falha no horizonte de **12 meses**.
  3. **Features Preditivas:** Material da tubulação, idade calculada (ano corrente menos ano de assentamento), diâmetro nominal ($mm$), extensão do trecho ($m$), histórico acumulado de intervenções prévias e regime de pressão operacional média ($mca$).
  4. **Validação Temporal Rigorosa:** A avaliação do modelo utilizará obrigatoriamente divisão temporal (*time-based train/test split*), treinando com dados anteriores a uma data de corte $T$ e testando no intervalo subsequente $[T, T + 12 \text{ meses}]$, sem qualquer vazamento de dados pós-evento (*data leakage*).
  5. **Explicabilidade:** O modelo deve obrigatoriamente fornecer a decomposição de fatores (Feature Importances / contribuição por atributo) para explicar cada posição do ranking e indicar explicitamente os fatores ausentes quando o cadastro for incompleto.
  6. **Tratamento de Incerteza:** Trechos com cadastro incompleto ou sem histórico acumulado não têm seu risco diminuído; ativam um índice aditivo de incerteza cadastral (**CA-009**).
- **Dependência Técnica e Justificativa:** Inclusão planejada do pacote `scikit-learn` (para Random Forest e métricas) ou uso dos estimadores de sobrevivência do `scipy.stats` já presentes no ambiente, cumprindo a Política de Dependências.

### DEC-009: Adoção da Arquitetura Lógica de Referência em Seis Camadas
- **Status:** Aceita
- **Responsável:** Helcio Nogueira
- **Data:** 2026-10-29
- **Contexto:** Necessidade de estruturar a separação entre fontes heterogêneas, núcleo de integração, modelo digital versionado, motores analíticos de decisão, assistente de IA e apresentação em duas telas.
- **Decisão:** Adoção formal do modelo em 6 camadas lógicas como referência arquitetural do AquaGraph.
- **Consequências:** Todas as especificações e contratos respeitam estritamente essas fronteiras de responsabilidade. As camadas representam papéis conceituais e não exigem processos distribuídos nem múltiplos bancos de dados no MVP.

### DEC-010: Modelo e Infraestrutura para o Assistente de IA Local
- **Status:** Aceita
- **Responsável:** Helcio Nogueira
- **Data:** 2026-10-29
- **Contexto:** Exigências de privacidade, sigilo e soberania sobre dados de redes de abastecimento (infraestrutura crítica) para a Camada 5 (Assistente de IA).
- **Decisão:** Execução local via **Ollama**, utilizando especificamente o modelo **Nemotron 3 Nano 4B** (~2,8–2,9 GB de download).
- **Justificativa:** Modelo compacto, de alta eficiência para tarefas de raciocínio estruturado e tool calling, com footprint de memória leve (~3 GB), viabilizando inferência local rápida em notebooks convencionais sem dependência de nuvem externa.
- **Consequências:** A implementação da funcionalidade `F09` terá como alvo a interface REST local do Ollama (`http://localhost:11434`), configurando o modelo `nemotron-3-nano:4b` com fallback seguro para mensagens de indisponibilidade caso o daemon do Ollama não esteja ativo em tempo de execução.

### DEC-011: Desacoplamento e Não-Obrigatoriedade do Assistente de IA
- **Status:** Aceita
- **Responsável:** Helcio Nogueira
- **Data:** 2026-10-29
- **Contexto:** Evitar que a indisponibilidade ou latência de um modelo de linguagem prejudique a operação central da aplicação.
- **Decisão:** A interface acessa o Modelo Digital e os motores analíticos diretamente via serviços de aplicação. O assistente de IA atua como componente auxiliar e não é dependência mandatória de nenhuma tela, alerta, cálculo de prioridade ou simulação.

### DEC-012: Perfil do Usuário e Foco de Valor de Mercado
- **Status:** Aceita
- **Responsável:** Helcio Nogueira
- **Data:** 2026-10-29
- **Contexto:** Definição do usuário-alvo prioritário e do perfil comprador para orientar narrativa, requisitos operacionais e casos de uso do AquaGraph.
- **Decisão:** Foco estrito em **profissionais técnicos e de engenharia de operadoras de saneamento básico (concessionárias privadas e autarquias públicas)** — Opção A aprovada.
- **Justificativa:** São as entidades que efetivamente operam as redes de distribuição, detêm a posse dos dados de telemetria/SCADA e executam as ordens de serviço de manutenção em campo. Afasta-se a premissa de que prefeituras operam diretamente a rede, evitando desvio de escopo para dashboards burocráticos.

### DEC-013: Implantação híbrida, persistência e processamento assíncrono
- **Status:** Aceita como arquitetura de implantação planejada; não executada
- **Responsável:** Helcio Nogueira
- **Data:** 2026-10-30
- **Contexto:** Permitir acesso dos avaliadores sem depender do notebook do desenvolvedor para banco, análises, simulações e operação convencional, mantendo o Nemotron local por privacidade e custo.
- **Decisão:** O sistema principal será planejado para uma VPS/servidor externo com Web App Streamlit, PostgreSQL, Caddy, APScheduler 3.x, worker Python, WNTR/EPANET, modelos analíticos, artefatos e backups. O Ollama/Nemotron 3 Nano 4B permanecerá no notebook e será acessado exclusivamente por caminho privado Tailscale. A comunicação com o modelo não é necessária para o núcleo operacional.
- **Persistência:** PostgreSQL para dados e estados; armazenamento persistente de arquivos para `.inp`, modelos e resultados grandes, com hash e metadados no banco.
- **Processamento:** Agendador registra tarefas; worker reivindica e executa uma tarefa pesada por vez inicialmente; estados, heartbeat, tentativas e idempotência são persistidos no PostgreSQL.
- **Disponibilidade:** A implantação externa deverá permanecer disponível por pelo menos um mês após a disponibilização aos avaliadores. A data de início, provedor, orçamento, RPO/RTO e capacidade final permanecem pendentes. Não há encerramento automático.
- **Compatibilidade:** Esta decisão altera a implantação física proposta em DEC-004 e a persistência provisória de DEC-006, mas preserva o monólito modular como arquitetura lógica e não introduz Redis, Celery, Kubernetes ou FastAPI sem necessidade comprovada.
- **Consequências:** Uma VPS é ponto único de falha; backups e reinicialização automática não equivalem a alta disponibilidade. Nenhum segredo, PostgreSQL ou endpoint Ollama será exposto publicamente.

### DEC-014: Classificação da incerteza cadastral
- **Status:** Aceita
- **Responsável:** Helcio Nogueira
- **Data:** 2026-10-31
- **Aprovação:** Product Owner aprovou explicitamente a DEC-014 nesta sessão.
- **Contexto:** O contrato de AvaliacaoPrioridade exigia um enum não nulável sem definir seus valores; o modelo aceitava qualquer string não vazia.
- **Decisão:** Definir exclusivamente os valores `baixa`, `media`, `alta` e `indeterminada`, com os significados normativos registrados em contracts/README.md, seção 2.13. Baixa indica sustentação cadastral disponível, rastreável e consistente sem lacunas relevantes; media indica limitações parciais; alta indica comprometimento substancial; indeterminada indica evidência insuficiente para classificar e não equivale a baixa.
- **Invariantes:** Campo obrigatório, não nulável e sem padrão. Incerteza cadastral não é probabilidade de falha nem calibração. Cadastro incompleto e incerteza media, alta ou indeterminada não reduzem automaticamente score_prioridade, categoria ou atenção preventiva, em conformidade com DEC-008/CA-009.
- **Limites:** Não define fórmula de ajuste do ranking ou limiares de classificação automática. A classificação F07 deve ser justificável pelos fatores ausentes e evidências utilizadas.
- **Impactos:** Restringe strings anteriormente aceitas pelo modelo; valores fora do conjunto passam a ser inválidos, sem conversão silenciosa de registros. Preserva nome, obrigatoriedade, nulabilidade e demais campos. Sincronizar modelo, testes e referência da F07; nenhum consumidor Python adicional identificado na inspeção desta entrega.
- **Pendência relacionada:** PND-015 resolvida pela aprovação desta decisão; PND-011 permanece aberta.

### DEC-015: Separação das telas e reprodução temporal determinística
- **Status:** Aceita — escopo documental do MVP
- **Responsável:** Helcio Nogueira
- **Data:** 2026-11-01
- **Contexto:** O MVP precisa demonstrar uma operação que evolui ao longo do tempo sem alegar telemetria real, mantendo os testes hipotéticos separados da observação operacional.
- **Decisão:** A Tela 1 — Monitoramento Operacional — consumirá estados hidráulicos previamente preparados e persistidos. Um relógio de demonstração e consultas agendadas liberarão as amostras em ordem temporal. A Tela 2 — Simulação e Testes — permitirá alterar parâmetros suportados e executar cenários sob solicitação a partir de uma referência identificada.
- **Invariantes:** A consulta da Tela 1 não recalcula a hidráulica nem expõe amostras futuras; atualizar o navegador não avança o relógio. Resultados da Tela 2 não alteram a sequência da Tela 1, seus alertas, medições, relógio ou históricos de treino/avaliação.
- **Proveniência:** O modelo Net3, os resultados EPANET/WNTR, o mock data complementar e os resultados ilustrativos são categorias distintas. Nenhuma delas será apresentada como medição real de concessionária.
- **Limite:** A decisão não constitui integração de telemetria real nem comprova que a Net3 já foi obtida, importada ou simulada; essas etapas permanecem bloqueadas até haver artefato e evidências.

### DEC-016: Net3 como setor único do MVP
- **Status:** Aceita — definição do MVP
- **Responsável:** Helcio Nogueira
- **Data:** 2026-11-01
- **Contexto:** A Net3 será usada como rede demonstrativa completa, sem criar uma subdivisão artificial para o protótipo.
- **Decisão:** A Net3 inteira será tratada como um único setor operacional demonstrativo. Não haverá particionamento interno em Setor Alpha, Setor Beta ou subsetores derivados da Net3 no MVP.
- **Consequências:** A abstração de consulta por setor permanece por compatibilidade contratual, mas terá um único contexto Net3 e não filtrará partes da rede.
### DEC-017: Configuração do relógio de demonstração Net3
- **Status:** Aceita — configuração aprovada pelo Product Owner; implementação operacional pendente.
- **Responsável:** Helcio Nogueira.
- **Data:** 2026-11-01.
- **Decisão:** 1 hora simulada equivale a 1 minuto real (60 segundos reais), fator de aceleração 60. Amostras horárias, consulta a cada segundo, pausa/retomada explícitas e término sem reinício automático.
- **Semântica:** Amostra zero no início; cada amostra seguinte vence após 60 s de tempo ativo. Pausa não consome tempo; consulta não avança o cursor. Nova reprodução exige novo ID.
- **Rastreabilidade:** contracts/replay-temporal.md descreve os arquivos de preparação, relógio e esquema PostgreSQL registrado antes da implementação da liberação.
- **Limites:** Aprovar o relógio não implementa PostgreSQL, agendador, worker ou replay operacional. O núcleo isolado e arquivos completos não substituem essa integração.
- **Impactos:** PND-018 resolvida quanto à configuração; PND-017 permanece pendente de implementação e validação transacional no PostgreSQL. Nenhuma dependência ou contrato de entidade existente é alterado.

### DEC-018: PostgreSQL local isolado para desenvolvimento do replay
- **Status:** Aplicada e verificada no ambiente de desenvolvimento; não constitui implantação operacional.
- **Responsável:** Equipe Técnica / Helcio Nogueira.
- **Data:** 2026-11-01.
- **Autorização:** O PO informou não possuir instância de desenvolvimento e solicitou preparar o ambiente antes da integração do replay; download/inicialização local foram autorizados nesta sessão.
- **Escolha:** PostgreSQL 17.11, distribuição EDB 17.11-5 Windows x64, ZIP oficial identificado na página de binários da EDB. Nenhum PostgreSQL/Docker instalado foi encontrado na verificação prévia.
- **Justificativa:** Atende à persistência PostgreSQL já definida na DEC-013, sem substituir o replay operacional por SQLite ou armazenamento em memória. Instância local permite verificar a integração antes da implantação externa.
- **Isolamento:** 127.0.0.1:55432, banco/usuário aquagraph_dev sem superuser/createdb/createrole, UTF8, UTC e SCRAM-SHA-256. Binários, cluster e credenciais em LOCALAPPDATA/AquaGraph/PostgreSQL-17.11-5, fora de Git/OneDrive, com ACL privada.
- **Execução:** Controle explícito por scripts; sem serviço Windows, inicialização automática, alteração global de PATH ou dados reais. Senhas aleatórias não são exibidas nem versionadas.
- **Integridade:** ZIP obtido em https://get.enterprisedb.com/postgresql/postgresql-17.11-5-windows-x64-binaries.zip; SHA-256 local observado 80379b2c04d51c30225532e0ae04509899141e9957ed096fe749d7fd9df8f82f. Não foi afirmada comparação com checksum publicado independentemente pela EDB.
- **Evidência:** implement/data/environment/postgres-dev-validation.json e implement/tools/POSTGRES-DEV.md. Testes de conexão, privilégios, gravação/leitura com rollback, senha inválida e parada/reinício aprovados.
- **Dependências:** Nenhum pacote Python/driver novo foi adicionado. A integração da aplicação com o banco permanece pendente, assim como tabelas, consultas restritas e worker/agendador.
- **Falhas corrigidas:** Ajustes do lançador PowerShell e do teste de autenticação; cluster/credenciais preservados durante a retomada. A verificação final passou.
- **Limite:** PostgreSQL de desenvolvimento disponível não equivale a replay integrado nem resolve PND-017 operacionalmente.

### DEC-019: Replay PostgreSQL local com papéis restritos e transações
- **Data:** 2026-11-01 (America/Sao_Paulo; evidências UTC em 2026-11-02).
- **Status:** Implementada e validada localmente; revisão/versionamento pendentes.
- **Responsável:** Equipe Técnica / Helcio Nogueira.
- **Contexto:** O PO atribuiu a implementação da PND-017: importar séries, criar tabelas, liberação transacional, consultas restritas, worker e agendador.
- **Decisão:** Aplicar o desenho de contracts/replay-temporal.md no PostgreSQL 17.11 local, com referência append-only, replay_runs/replay_releases e fila replay_jobs. Não usar banco em memória ou SQLite como substituto.
- **Concorrência:** SELECT FOR UPDATE serializa transições; cursor, liberações e confirmação do job são atômicos. Chaves únicas impedem duplicação e SKIP LOCKED permite workers concorrentes. Conexão perdida antes do commit não confirma publicação.
- **Acesso:** Papéis de preparação, agendamento, worker e leitura separados. Proprietário NOLOGIN sem superuser. Leitor acessa apenas views temporais; nenhum papel de aplicação lê a referência completa ou recebe credenciais administrativas.
- **Stack:** Usar o psql já instalado com subprocess da biblioteca padrão, sem pacote Python novo. Justificativa: cobre as operações desta fatia local e mantém a política de dependências. Cliente limitado à instância Windows de desenvolvimento; portabilidade e implantação externa não validadas.
- **Relógio:** DEC-017 preservada: 1 h simulada/60 s reais, consulta-alvo 1 s compensada pelo processamento, pausa/retomada e término sem loop. O serviço não inicia por consultas do navegador.
- **Evidência vigente (2026-11-07):** 43 testes aprovados com PostgreSQL real, zero falhas/erros/ignores, inclusive constraint de velocidade, concorrência, rollback e conexão interrompida. Schema versão 2; hashes das migrações 001/002 conferidos e constraint hydraulic_link_velocity_required validada. Prova real: 3600 s simulados liberados em 61,328325 s reais; amostra seguinte oculta. Ver implement/data/environment/replay-postgres-validation-schema-v2.json e replay-postgres-final-tests.json. Manifestos anteriores de schema 1 são históricos, com tempos/contagens originais preservados.
- **Limites:** Backend de replay local, sem UI integrada, implantação pública ou análises F07/F10. analyzed_at continua NULL. Não confundir reprodução de resultados simulados com telemetria real ou validação operacional de concessionária.
- **Contrato:** Adendo 1.1 de replay-temporal.md descreve API/persistência; artefatos preparados v1 e modelos de domínio existentes permanecem compatíveis.

### DEC-020: Enriquecimento mock complementar determinístico da Net3

- **Data:** 2026-11-07.
- **Status:** Implementada para revisão da PND-019; faixas ilustrativas reversíveis.
- **Contexto/autorização:** PO solicitou criar os mocks complementares da PND-019 e definiu main como base. Necessário completar cadastro/histórico sem modificar a referência hidráulica.
- **Decisão:** Dataset auxiliar v1 separado em mocks/net3-complementar/v1, gerador 1.0.0, semente 19019 e referência 2026-11-01T00:00:00+00:00. Vínculo exato aos IDs Pipe obtidos por adaptador WNTR, hash conferido com a proveniência; setor único net3.
- **Regras:** SHA-256 por versão/semente/ID/campo; materiais de lista explícita, instalação 1960–2015, profundidade 0,6–2,0 m. Lacunas determinísticas preservam null; idade derivada da instalação na referência. Histórico anterior à referência e posterior à instalação, mantendo o ID nos reparos/substituições. Manifesto registra regras completas, contagens, hashes e limites; recusa de sobrescrita.
- **Fronteiras:** Inventário acústico sintético desativado, sem sinal/leitura. Nenhuma geometria WGS84 inventada a partir do desenho Net3. Formato auxiliar de preparação documentado em mocks/net3-complementar/README.md; não altera entidades canônicas nem consumidores. Inspeções/intervenções validadas pelos modelos existentes.
- **Tempo:** atualizado_em identifica disponibilidade; records_as_of filtra conhecimento futuro, sem reconstruir cadastro passado. Fatos sintéticos não comprovam ausência de falhas, elegibilidade temporal ou calibração; PND-011 preservada.
- **Dependências:** Nenhuma nova; biblioteca padrão e WNTR existente apenas para inventário, isolado do gerador. Sem banco, UI, LLM ou execução EPANET. Arquivo .gitattributes local preserva os bytes JSON para seus hashes, sem alterar regra global.

### DEC-021: Integração complementar F01/PostgreSQL/UI

- **Data:** 2026-11-07; implementada e tecnicamente validada por solicitação do PO após aprovação da PND-019. Correções documentais em nova revisão antes da integração/versionamento.
- **Recorte:** Ingestão dos cinco JSONs complementares, relatório de qualidade, persistência append-only separada e UI somente de consulta com replay liberado. Não declara F01/F02/F03 completas, GIS/SCADA, Tela 2 ou calibração F07/F10.
- **Contrato:** contracts/integracao-mocks.md v1; modelos canônicos preservados. Migração 003 e consumidor Python/UI sincronizados. Sem coordenadas inventadas; cadastro auxiliar mantém origem mock e topologia Net3 identificadas separadamente.
- **Tempo e segurança:** Leitor somente views filtradas pela amostra efetivamente liberada; UI não importa arquivos nem inicia o worker. Relatório privado preserva inválidos; duplicatas/vínculos ausentes não são resolvidos silenciosamente.
- **Dependência justificada e aplicada:** Streamlit previsto na DEC-005 estava ausente; biblioteca padrão e stack científica não fornecem seu runtime nem AppTest. Instalado streamlit==1.67.0, release estável de 2026-11-05, com pin em requirements.txt. Fonte oficial: https://docs.streamlit.io/develop/quick-reference/release-notes/2026. Dry-run inspecionou as dependências transitivas; numpy/pandas/WNTR existentes preservados e pip check sem conflitos. Sem framework alternativo, driver de banco ou serviço externo novo.
- **Evidência vigente:** integration-mocks-postgres-validation.json registra schema 3, 168 registros/117 tubulações e 59 testes aprovados, sem falhas/erros/ignorados, incluindo PostgreSQL real e AppTest. Prova real: 3600 s simulados em 61,443276 s reais. Relatório: implement/reports/integration-mocks-postgresql.md. Inspeção visual no navegador não verificada; não confundir AppTest com validação visual ou operacional.

### DEC-022: Mapa esquemático selecionável da Tela 1

- **Data:** 2026-11-07.
- **Status:** Implementada e validada localmente por testes de traçado/PostgreSQL/AppTest; clique real e inspeção visual no navegador não verificados (host de acesso indisponível). Mapa cartográfico permanece pendente.
- **Decisão:** Quando a Net3 possuir coordenadas de desenho sem CRS validado, a Tela 1
  exibirá um mapa esquemático interativo derivado exclusivamente do traçado do
  modelo. A representação será identificada como “Mapa esquemático da Net3” e
  não será apresentada como mapa geográfico.
- **Invariantes:** A seleção do trecho usa o mesmo snapshot temporal, dataset e
  reprodução da consulta detalhada. A ausência de uma leitura hidráulica não
  remove uma geometria selecionável; a ficha informa a ausência. O fundo
  cartográfico somente poderá ser habilitado após validação de CRS.
- **Dependência:** Plotly é usado apenas para interação visual e seleção de
  linhas; plotly==6.5.0 fixado em `requirements.txt` e instalado. A stack
  matplotlib existente não fornece eventos de seleção Streamlit para a linha;
  Plotly reutiliza st.plotly_chart, sem novo serviço/bridge JS. O adaptador
  encapsula WNTR; o serviço exige hash igual ao snapshot e a UI recebe só
  polilinhas de desenho. Vértices preservados; pontos de interação internos
  são interpolação visual, sem inferência de geometria geográfica/hidráulica.
- **Navegação:** mapa, ficha e detalhes usam snapshot fixo por reprodução/dataset
  até “Atualizar consulta”; callback único por origem sincroniza lista/destaque.
  Troca de contexto reinicia seleção/detalhe; retorno ao mapa mantém o trecho.
- **Continuidade:** F05/T05-08–12 continuam pendentes. Snapshot de pressões/vazões
  não é checkpoint do motor; reconstituição/equivalência precisa ser validada
  antes de implementar simulação a partir daquele instante.

### DEC-023: Centro Operacional da Tela 1 e ponto de atenção descritivo

- **Data:** 2026-11-08.
- **Status:** Provisória — implementada na branch `feature/tela1-refinamento-visual`; aguarda ratificação do PO.
- **Contexto:** As referências `docs/design/frontend-reference.png` e `Ref 4.mp4`
  pedem cabeçalho operacional, indicadores de topo, ficha em cartões e um alerta
  investigativo com níveis A (setor), B (trechos) e C (ponto exato). F04/F10
  (ocorrências, detector e localização calibrados) não estão implementadas.
- **Decisão:** A Tela 1 exibe cabeçalho “AquaGraph · Centro Operacional”, estado
  da reprodução (“Monitoramento Operacional ao Vivo” somente quando o estado é
  `executando`), amostra do snapshot e selo de dados sintéticos; KPIs de total de
  tubulações e extensão calculados do modelo Net3 (117 tubulações, 65,7 km — o
  valor “136 km” do vídeo de referência pertence à cidade fictícia e não foi
  copiado), instante simulado e amostra liberada. O banner é um **ponto de atenção
  investigativo descritivo**: junção com maior queda de pressão no instante
  exibido em relação à média das amostras já liberadas (consulta única, limitada
  ao snapshot). Nível A = setor Net3 (DEC-016); Nível B = trechos adjacentes ao
  nó, com extensão da área de busca; Nível C = fora do escopo.
- **Invariantes:** Anomalia descritiva ≠ vazamento confirmado e ≠ detecção F10;
  o texto explicita que a série Net3 de referência não contém vazamento injetado
  (as quedas observadas decorrem de demanda e manobras de bombas, p.ex. nó 61 na
  amostra 5, quando a bomba 335 desliga por nível). Limiar de exibição de 1,0 mca
  é heurístico, não calibrado. Exige ao menos 2 amostras liberadas; com menos,
  informa indisponibilidade. Cálculo em `src/services/attention_service.py`; a UI
  só apresenta. Nenhuma consulta avança o relógio ou lê amostra futura.
- **Sem nova dependência:** HTML/CSS via Streamlit e Plotly já pinados.
- **Pendências:** T04-01/T04-02 (ocorrência com evidências e hipóteses), F10 e
  calibração do limiar continuam pendentes.
- **Ajuste de apresentação (TUI-02 parte B, 2026-11-10, branch
  `feature/ui-explicacoes-visual`):** os KPIs saíram da fileira de métricas e foram para o
  subtítulo do cabeçalho ("117 tubulações · 65,7 km (modelo Net3, não cadastro real)"). O
  banner do ponto de atenção, os níveis A/B/C e a prioridade de ocorrência gravada (DEC-029)
  formam o bloco "Área de busca", ao lado do mapa, com um botão "Inspecionar trecho X" por
  candidato. Cálculo, limiar de 1,0 mca, textos de limitação e invariantes não mudaram.

### DEC-024: Tela 2 por execução pareada WNTR a partir do snapshot da Tela 1

- **Data:** 2026-11-08.
- **Status:** Provisória — implementada na branch `feature/f05-tela2-simulacao`; aguarda ratificação do PO.
- **Contexto:** A spec F05 §4.2 exige reconstituir o instante liberado antes de
  comparar cenários e proíbe tratar pressões/vazões exportadas como checkpoint.
  O EPANET 2.2 via WNTR não oferece checkpoint/restart equivalente.
- **Decisão:** Execução pareada desde t=0 sobre o INP original verificado por hash:
  referência inalterada e alternativa (cópia em memória) com a intervenção
  aplicada somente em t_origem = `elapsed_s` da amostra. Antes de comparar,
  verifica-se (a) que as execuções coincidem antes da origem e (b) que a
  referência reproduz a amostra liberada em todos os nós e ligações.
- **Tolerâncias:** reprodução da amostra liberada 0,001 mca e 0,001 L/s — a saída
  binária do EPANET é float32; o erro observado foi 0 mca e ≤ 3e-5 L/s (amostras
  0, 1, 5, 15, 20, 100, 168). Pré-origem 0,01 mca e 0,01 L/s — a divisão do trecho
  no vazamento altera o sistema linear e o caminho de convergência do EPANET
  (ACCURACY 0,001); ruído observado ≤ 3,7e-3 L/s em trechos comuns (p.ex. 113, 116,
  215, 311). Ambas ficam ao menos 10× abaixo dos limiares de efeito exibidos (0,1).
  Revisão independente (2026-11-08) motivou a separação das duas tolerâncias.
- **Intervenções suportadas:** (1) bomba ligada/desligada a partir da origem, com
  precedência da intervenção sobre os controles por horário posteriores da bomba
  (controles anteriores preservados) — aplica-se à bomba 10; a bomba 335 tem
  controles por nível do tanque 1 e é bloqueada com motivo, pois suspendê-los só
  após a origem alteraria o período anterior (regra com `SYSTEM TIME` foi
  recusada pelo EPANET no ensaio); velocidade relativa não suportada.
  Manter o estado da origem só é aceito se algum controle por horário mudaria a
  bomba dentro do horizonte (ex.: manter a bomba 10 desligada após 15 h suspende a
  reabertura das 25 h); caso contrário, a manobra é recusada por não ter efeito.
  (2) vazamento hipotético: trecho dividido no ponto médio na cópia (montante
  mantém o ID) e demanda fixa de 0–100 L/s ativa a partir da origem
  (demand-driven, sem dependência de pressão). Recusado em trechos com controle
  automático, válvula de retenção ou estado inicial fechado (ex.: 330), pois a
  divisão não replica controles na metade nova; aviso EPANET de nó desconectado
  também recusa o resultado.
- **Horizonte e registro:** horizonte de 0–24 h limitado à duração do modelo (168 h).
  O resultado registra opções hidráulicas, relógio/padrões, níveis dos tanques,
  cargas dos reservatórios, estados das bombas e número de controles na origem.
- **Invariantes:** Nada é gravado no banco; a Tela 2 não consulta a reprodução nem
  lê amostras futuras (o horizonte é projeção das duas execuções). Resultados têm
  `execution_id`, `scenario_id` e versão próprios e ficam só na sessão. Os
  widgets da Tela 1 são preservados durante a navegação de ida e volta.
- **Contrato:** `Alteracao.componente_tipo` (contrato 2.10) não contempla bomba;
  a execução usa estrutura própria (`PumpIntervention`/`LeakIntervention`) sem
  persistir `Cenario`. Inclusão de `bomba`/`ligacao` no enum exige decisão do PO.
- **Sem nova dependência:** WNTR/Plotly/Streamlit já pinados; tema visual em
  `.streamlit/config.toml` (raiz e `implement/`), apenas apresentação.

### DEC-025: Priorização preventiva por heurística transparente enquanto o modelo da DEC-008 não é elegível

- **Data:** 2026-11-08.
- **Status:** Provisória — implementada na branch `feature/f07-priorizacao-preventiva`; aguarda ratificação do PO.
- **Contexto:** A DEC-008 aprovou modelo preditivo treinado (Random Forest/sobrevivência)
  com divisão temporal; não há base temporal elegível (PND-011), o dataset é mock
  e `scikit-learn` não foi adicionado. CA-009 exige que cadastro incompleto não
  reduza a prioridade.
- **Decisão:** Ranking por índice relativo em [0, 1] com pesos **declarados, não
  aprendidos**: Material 0,25 (fragilidade ordinal: ferro fundido 0,8; ferro dúctil
  0,5; PVC 0,4; PEAD 0,3), Ano de Instalação 0,25 (idade/60, saturada), Histórico de
  Falhas 0,30 (vazamentos/rompimentos/2, saturado) e Pressão média 0,20 (média das
  amostras liberadas nas extremidades, normalizada no setor). **Regra v1 (histórica,
  substituída pela correção de 2026-11-09 abaixo):** fator ausente recebe
  imputação conservadora = percentil 75 dos valores observados no setor (0,75 se
  nenhum) e soma `ajuste_incerteza` de 0,05 por fator crítico ausente (Material,
  Ano, Histórico). Trecho sem registros de eventos/inspeções/intervenções tem o
  histórico tratado como **ausente** (o README dos mocks afirma que ausência de
  eventos não comprova ausência de falhas). Categorias: crítica ≥ 0,75; alta ≥ 0,6;
  média ≥ 0,4; baixa ≥ 0,2; incerteza alta/indeterminada nunca abaixo de média.
- **Invariantes:** Rótulo “heurística transparente, não modelo treinado” na UI;
  `modelo_id = f07-heuristica-transparente-v1`; `propensao_falha_12m` recebe o
  índice por exigência do contrato 2.13 e não é probabilidade calibrada; sem
  métricas de economia ou acurácia. Prioridade preventiva ≠ prioridade de
  ocorrência (banner F04 é separado). Cálculo em `src/services/priority_service.py`.
- **Resultado histórico v1 no dataset mock (amostra 25):** 10 crítica, 50 alta, 54 média, 3 baixa;
  os 19 trechos com incerteza alta ficam entre as posições 1 e 55 de 117.
- **Pendências:** T07-01/T07-08 (modelo treinado e validação temporal), PND-011.

#### Correção autorizada da DEC-025 — 2026-11-09, T07-02/T07-07

O PO solicitou corrigir os achados A1–A3 da revisão, mantendo as branches
separadas. A implementação passa a `f07-heuristica-transparente-v2`:

- Fator ausente recebe **1,0**, o limite superior normalizado, no lugar do P75.
  Pesos/faixas e ajuste de 0,05 por fator crítico ausente são preservados.
  Isso impede que ocultar um fator desfavorável do mesmo ativo reduza seu índice
  ou categoria. O fator continua ausente no contrato (`valor=None`), com a
  imputação explicada. Não é garantia de posição ordinal entre ativos.
- Sem evento positivo de vazamento/rompimento, Histórico permanece ausente;
  laudo inconclusivo/manutenção preventiva não prova zero falhas. Contagens
  positivas não afirmam cobertura histórica completa.
- A qualidade completa usa `completo`, conforme o enum; baixa incerteza também
  exige ausência de lacunas hidráulicas. A fixture antiga com qualidade
  `cadastro` é corrigida.
- Não há contrato, peso, threshold, dependência, banco ou branch integrado
  alterado. A nova versão identifica a mudança de cálculo. Consequência:
  índices mais conservadores e possíveis empates/saturação em ativos incompletos.
- A correção não ratifica automaticamente o recorte provisório como substituto
  do modelo treinado da DEC-008; PND-011 e T07-01/T07-08 continuam pendentes.

### DEC-026: Experimento F07 treinado exclusivamente em dados sintéticos

- **Data:** 2026-11-09; autorizado expressamente pelo PO nesta sessão:
  “Criar experimento de treinamento sintético, identificado como não validado
  operacionalmente”. Implementação em `feature/f07-modelo-treinado-sintetico`,
  após o commit de correção `0cb97ed`.
- **Recorte:** gerar dataset temporal novo, sem reutilizar ausência de eventos
  dos mocks como classe negativa; rotular horizonte de 12 meses, purgar treino
  cujo desfecho cruza o teste e exigir atributos conhecidos na origem. A fonte
  geradora é sintética e suas relações são escolhas experimentais declaradas.
  Métricas medem aprendizado dessas relações, não desempenho em concessionária.
- **Dependência justificada:** biblioteca padrão e stack atual não oferecem
  RandomForestClassifier. `scikit-learn==1.9.1` instalado para treinamento e
  métricas após dry-run; transitivas novas: `joblib==1.6.0`,
  `threadpoolctl==3.8.0`, `cloudpickle==3.1.2`. Todos os pins no requirements;
  numpy/scipy existentes preservados e `pip check` sem conflitos. A alternativa de ajuste
  de sobrevivência SciPy exigiria outro modelo/contrato de censura. A inferência
  usa exportação JSON das árvores, sem pickle/joblib carregado na interface.
- **Separação:** preservar ranking heurístico v2; painel experimental opcional
  e identificado. Treino só por CLI, nunca no rerun. Explicação local por
  ablação contra referência do treino, não SHAP nem efeito causal; avaliação
  temporal versus baseline constante com limiar fixado antes do teste.
- **Pendência:** PND-011 operacional permanece aberta. Não há alegação de
  calibração, generalização para outras redes ou autorização de uso operacional.
- **Fontes técnicas:** [RandomForestClassifier](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html),
  [prevenção de leakage](https://scikit-learn.org/stable/common_pitfalls.html),
  [importância por permutação](https://scikit-learn.org/stable/modules/permutation_importance.html).

### DEC-027: Revisão temporal e fila experimental de inspeções F07

- **Data:** 2026-11-09; autorizada pela revisão solicitada pelo PO.
- **Protocolo:** spec F07 §10: validação 2022 depois do ajuste 2018–2021;
  escolha de configuração por top-30 (ganho mínimo dois positivos), desempate
  por AP; limiar por F2 em validação. Teste 2023 congelado, mais verificação 2024
  não usada para seleção. Quatro configurações limitadas, sem tuning no teste.
- **Semântica:** classificação por limiar, capacidade top-K e atenção por
  cadastro incompleto são medidas distintas e serão reportadas separadamente.
  Prognóstico 12 meses não é detector F10 nem alerta de vazamento atual.
- **Integração:** fila RF experimental selecionável por Pipe, protegida por
  ausências; preservar heurística v2 e referências congeladas. Estado da
  aplicação registrado em README, docs/pendencias, tasks F07 e relatório usado
  nesta branch; PROJECT_STATE.md pertence à outra linha e não será importado.
- **Dados:** ampliar catálogo de evidência hidráulica via adaptador WNTR,
  mantendo INP e estado observado intactos. Não mudar a relação geradora do
  benchmark original nem fabricar melhora por rótulos mais fáceis.

### DEC-028: Velocidade de 30 ou 60 s por hora simulada e lançador da Tela 1 ao vivo

- **Data:** 2026-11-10.
- **Status:** Provisória — aguarda ratificação do PO (PND-024). Implementada na branch
  `feature/tela1-ao-vivo` (TAV-01, TAV-04 e TAV-05) e integrada em
  `feature/ui-explicacoes-visual`, que aguarda integração pelo PO.
- **Contexto:** No feedback de 10/11/2026 (plano `docs/plano-feedback-po-2026-11-10.md`,
  P1), o PO pediu que a Tela 1 acompanhe a rede "em tempo real", com agendador
  automático e "30 segundos como se fosse uma hora simulada". A DEC-017 fixou 60 s.
- **Decisão:** A velocidade é escolhida na criação da reprodução: 60 s reais por hora
  simulada (fator 60, padrão, DEC-017 preservada) ou 30 s (fator 120). Migração
  `004_replay_speed.sql`: constraint `acceleration IN (60,120)`, `transition` com o
  fator da própria reprodução em aritmética inteira (resultado idêntico para 60),
  sobrecarga `create_replay(id, preparação, seconds_per_hour)` só para o worker e
  coluna `seconds_per_hour` em `aq_operational.runs`. CLI `create --segundos-por-hora`.
  Lançador `implement/tools/demo_ao_vivo.py`: importa preparação e mocks
  (idempotente), cria `net3-ao-vivo-<AAAAMMDD-HHMMSS>` (padrão 30 s/h), inicia, roda o
  serviço com avaliação agendada até Ctrl+C e pausa a reprodução ao sair.
- **Invariantes:** Assinaturas e retornos anteriores preservados; reproduções
  existentes continuam a 60 s. Outro valor é recusado pelo banco. A consulta não
  avança o relógio; a liberação continua só pelo worker. O núcleo isolado
  `ReplayClock` permanece no fator 60. A 30 s/h, as 169 amostras terminam em 84 minutos.
- **Tela 1 ao vivo (TAV-05):** chave "Acompanhar ao vivo", ligada por padrão quando a
  reprodução escolhida está `executando`. Um fragmento Streamlit consulta a cada ~2 s só o
  estado/cursor (`NetworkQueryService.run_status`, papel leitor) e, quando sai amostra
  nova ou o estado muda, recarrega a página inteira (mapa, ficha, painel e cabeçalho no
  mesmo instante). Reprodução padrão: ver "Reprodução padrão e serviço parado", abaixo;
  valor já escolhido na sessão prevalece. Cabeçalho com selo
  "Ao vivo · 1 h simulada a cada N s" e tempo desde a última liberação, com a próxima
  apenas estimada (o agendador pode atrasar cerca de 2 s). Ficha com a evolução do trecho
  nas últimas 24 amostras liberadas até o instante exibido. Painel "Situações mais críticas"
  lido das avaliações gravadas (DEC-029).
- **Ajuste da DEC-022 (navegação):** com o acompanhamento ligado, o snapshot deixa de ficar
  fixo até "Atualizar consulta" e segue o cursor. A origem fixada da Tela 2 não muda.
  Widgets da Tela 1 usam `persist_state="page"` e os expanders têm estado no servidor,
  então trecho, camada F07, chave, reprodução e expanders abertos sobrevivem à ida e
  volta da Tela 2 e às recargas ao vivo. A primeira versão afirmava isso sem cumprir no
  navegador; a correção foi provada com Playwright em 6 idas e voltas. Com a chave
  desligada, vale o comportamento anterior. Ao pausar, concluir ou falhar, as consultas
  automáticas param e a tela diz o que fazer em cada estado.
- **Reprodução padrão e serviço parado:** padrão é a `executando` com atividade recente do
  worker (`last_real_at` nos últimos 30 s). Em execução sem atividade do worker (`last_real_at`)
  há mais de 15 s, o selo fica âmbar tracejado ("serviço de reprodução parado?"); a regra
  anterior (sem amostra nova além de segundos por hora + 15 s) acusava parada logo depois de
  pausar e retomar, porque o tempo desde a última liberação inclui a pausa (revisão r2,
  corrigido na TUI-02 parte B, 2026-11-10). A avaliação gravada mais nova
  também recarrega a página, então o painel não fica uma amostra atrás.
- **Code review (2026-11-10, `a644030`):** `run_status` só lê a view de avaliações se ela
  existir (`to_regclass`); sem a migração 005, `latest_assessed` volta nulo e o
  acompanhamento continua. A estimativa da próxima amostra (`next_release_in_s`) fica nula
  quando já passou mais de um período mais 5 s desde a última liberação (pausa ou atraso),
  porque a view não expõe o tempo ativo; a tela diz "próxima sem estimativa". A evolução do
  trecho só é relida do banco quando mudam o trecho ou a amostra exibida (`93d6e2f`).
- **Limites:** PostgreSQL local de desenvolvimento; sem serviço instalado, implantação
  externa ou telemetria real. A tela consulta, nunca avança o relógio nem escreve.
- **Sem nova dependência.**

### DEC-029: Avaliação agendada de riscos operacionais, níveis e limiares

- **Data:** 2026-11-10.
- **Status:** Provisória — aguarda ratificação do PO (PND-025). Implementada na branch
  `feature/tela1-ao-vivo` (TAV-02 e TAV-03) e integrada em
  `feature/ui-explicacoes-visual`, que aguarda integração pelo PO.
- **Contexto:** O PO pediu (P3/P4) que "o modelo" rode de forma agendada sobre a
  telemetria simulada gravada no banco e mostre ao operador os riscos, onde dar
  prioridade de atenção e quando acionar a equipe técnica. Até aqui, ponto de atenção
  e ranking F07 eram calculados só ao abrir a página, sem registro. F10 (detector) e a
  calibração de limiares não existem.
- **Decisão:** O serviço agendado (`serve --avaliar-riscos`) avalia, depois de cada
  liberação, as amostras liberadas ainda sem avaliação (1 por ciclo, lote configurável) e grava uma
  avaliação por (reprodução, amostra, modelo). Modelo `risco-operacional-limiar-v1`,
  **heurística declarada, não modelo treinado**. Nível sobre a maior queda de pressão de
  junção em relação à média das amostras liberadas, pelo mesmo cálculo do ponto de
  atenção da DEC-023 (`attention_service.pressure_attention`, reutilizado):
  **Monitorar** (queda < 10 mca), **Atenção do operador** (10 ≤ queda < 20) e
  **Acionar equipe técnica** (queda ≥ 20). Com menos de 2 amostras liberadas, o
  registro é `indisponivel`. O payload traz amostra e instante simulado, nível, motivo,
  recomendação, nó/queda/pressão/média, trechos candidatos, limiares, as 5 primeiras
  prioridades F07 (heurística v2, DEC-025) e as 5 primeiras da fila RF experimental
  sintética (DEC-026/DEC-027), ou `indisponivel` com motivo, e as limitações.
- **Persistência:** migração `005_risk_assessments.sql`: tabela privada append-only,
  função `aq_api.record_risk_assessment` do worker (só amostra liberada, idempotente,
  primeira avaliação prevalece, marca `analyzed_at`) e views do leitor
  `aq_operational.risk_assessments` e `risk_pending`, limitadas às amostras liberadas.
- **Invariantes:** Não é detecção F10 nem vazamento confirmado. A série Net3 de
  referência não contém vazamento injetado: os níveis refletem demanda e manobras de
  bombas e reservatórios. Limiares não calibrados, para demonstrar o mecanismo. A
  prioridade preventiva (F07, 12 meses) fica em lista separada e não se soma ao nível
  de ocorrência. Falha na avaliação é contada e registrada em log, sem impedir a
  liberação de amostras. Nada da Tela 2 entra na avaliação ou no treino (P6).
- **Resultado na série Net3 completa (169 amostras, teste
  `test_serie_net3_completa_avaliada_sem_falhas_e_distribuicao_dos_niveis`):** 1
  indisponível (amostra 0), 90 monitorar, 73 atenção e 5 acionar equipe (amostra 5, nó
  61; amostras 15 a 18, nó 10). A queda passa de 10 mca em 78 das 168 amostras
  comparáveis e de 20 mca em 5; maior queda 23,8 mca (amostra 15).
- **Sem nova dependência.**
- **Apresentação (TAV-05):** o painel "Situações mais críticas · avaliação agendada" da
  Tela 1 lê `aq_operational.risk_assessments` pelo papel leitor, para a amostra exibida ou
  a mais recente avaliada até ela. Mostra faixa do nível com cor semântica, motivo,
  recomendação, instantes simulado e da execução, lista operacional (nó e trechos
  candidatos com "Ver no mapa") e, separadas, as listas preventivas F07 e RF, além do
  histórico dos níveis e das limitações. A interface só mapeia nível para cor; limiares e
  textos vêm do payload.
- **Correções da revisão independente (2026-11-10):** `--dataset-id` não visível é
  recusado antes do serviço e, sem cadastro visível, F07/RF ficam `indisponivel` (não
  se grava ranking sem cadastro); queda exibida truncada em 2 casas, sem contradizer o
  nível; lote padrão de 1 amostra por ciclo.
- **Apresentação revista (TUI-02 parte B, 2026-11-10):** o painel foi dividido. A faixa do
  nível e o histórico ficam logo abaixo do cabeçalho; a prioridade de ocorrência gravada vai
  para o bloco "Área de busca", ao lado do mapa, com "Inspecionar trecho X" no lugar de "Ver
  no mapa"; as listas Top 5 F07 e RF ficam num expander abaixo do mapa; limitações e método
  em outro expander. O payload gravado não mudou.
- **Code review (2026-11-10, `93d6e2f`):** a queda exibida é truncada pela representação
  decimal do valor (0,29 continua 0,29; antes, o cálculo em ponto flutuante dava 0,28), e a
  lacuna de cadastro é calculada uma vez por avaliação. Nível, `model_id` e limiares não
  mudaram.
- **Pendências:** ratificação dos níveis e limiares pelo PO (PND-025); calibração; F10.

### DEC-030: Avaliação de sensores virtuais por discriminação entre duas hipóteses simuladas (F06)

- **Data:** 2026-11-10; pedido do PO e da equipe (“faltou sensores novos” na intervenção hipotética da Tela 2; “ganho de sensitividade com novos sensores” citado no workshop como diferencial).
- **Status:** Provisória — aguarda ratificação do PO (PND-023). Implementada na branch `feature/f06-sensores-virtuais` e integrada em `feature/ui-explicacoes-visual`, que aguarda integração pelo PO.
- **Contexto:** spec F06 §4 pede medir ΔP/ΔQ previsto entre cenários no ponto e confrontar com o ruído do instrumento; `Cenario` não é persistido no MVP (DEC-024) e a Net3 não tem sensores físicos de pressão ou vazão cadastrados (o mock complementar tem 6 sensores acústicos de inventário desativados, sem coordenadas nem leituras).
- **Método de discriminação:** a partir da origem fixada da Tela 2, duas hipóteses H1 × H2 no mesmo horizonte (0–24 h, passo 1 h) executadas pelo serviço F05 (`run_scenario`, execução pareada WNTR/EPANET 2.2 com as verificações de reprodução e pré-origem da DEC-024). Modalidades: (a) **detecção** — H1 sem evento × H2 vazamento de Q L/s no trecho de origem; (b) **discriminação** — H1 vazamento no trecho de origem × H2 o mesmo Q em outro trecho aceito para vazamento. Sensor virtual: junção → pressão (mca); tubulação → vazão (L/s). Δ(t) = H2(t) − H1(t); avaliam-se o maior |Δ| e o primeiro instante em que ocorre.
- **Limiares do instrumento (assumidos, configuráveis na tela):** 0,5 mca para pressão (valor do `plan.md` F06) e 1,0 L/s para vazão. Representam resolução/ruído típico declarado, não medido nem calibrado. O CA-008 cita ΔP < 0,2 mca como “desprezível”; com o limiar padrão de 0,5 mca, diferenças entre 0,2 e 0,5 mca também resultam em `sem_ganho = true` — **decisão do PO:** confirmar 0,5 mca ou adotar 0,2 mca como padrão.
- **Regra do ganho (heurística declarada, não modelo treinado):** `sem_ganho = |Δ|máx < L`; ganho = 0 se sem ganho, senão `min(1, |Δ|máx / (5·L))` (satura em 5 × o limiar). Prioridade: alta se ganho ≥ 0,6 (|Δ| ≥ 3L), média se ≥ 0,4 (|Δ| ≥ 2L), baixa nos demais casos, inclusive sem ganho. O múltiplo 5 e os cortes 0,4/0,6 são escolhas reversíveis.
- **Sugestões ponto a ponto:** a mesma regra aplicada a todas as 92 junções e 117 tubulações, ordenadas por |Δ|/L; exibem-se as 5 primeiras. Um ponto por vez, sem otimização combinatória (fora do escopo da spec F06 §7): ganhos não se somam e pontos redundantes no mesmo caminho de vazão podem aparecer juntos.
- **Transparência:** cada recomendação traz justificativa textual; `sem_ganho = true` usa o texto do CA-008 e lista fatos topológicos do ponto lidos do INP (adjacência a reservatório/tanque/bomba/válvula, ramal sem fonte). Controles automáticos que mudam de estado entre as hipóteses (ex.: bomba 335 / trecho 330 por nível do tanque 1 em horizontes longos) são sinalizados, pois parte do Δ decorre do acionamento do controle.
- **Invariantes:** sensores e limiares nunca entram na simulação — as hipóteses são calculadas sem sensores e a avaliação é função pura sobre as séries (T06-06). Nada é gravado no banco; Tela 1 e reprodução não são alteradas. Acústica fora do cálculo.
- **Contrato:** campo opcional `sem_ganho` acrescentado à 2.12 com invariantes (sem ganho ⇒ ganho nulo/0 e prioridade baixa) e §5.2B documentada com a assinatura implementada; `cenarios_avaliados` recebe os IDs das hipóteses da sessão.
- **Fora desta decisão:** avaliação em cenários independentes dos usados para escolher (CA-016), outras causas (consumo anômalo, manobras), custo de instalação e viabilidade, nível de tanques e vazão de bombas como candidatos.
- **Sem nova dependência:** WNTR, networkx, Plotly e Streamlit já pinados.
- **Correção pós-revisão (2026-11-10):** (1) pisos do limiar no serviço — pressão ≥ 0,2 mca (o CA-008 trata ΔP < 0,2 mca como desprezível) e vazão ≥ 0,1 L/s (limiar de efeito da F05); valores menores são recusados, e a Tela 2 usa o mesmo mínimo. Antes, 0,01 mca classificava 83 junções com |ΔP| < 0,2 mca como “com ganho”, e 0,001 mca chegava à ordem do ruído de convergência (até 1e-2, DEC-024). (2) Só o reservatório tem carga fixa; para o tanque o contexto diz que o nível evolui com o balanço de vazões e amortece variações de pressão nas vizinhanças. (3) A vazão no trecho do vazamento é lida na metade ligada ao nó inicial do INP, que mantém o ID original; o sentido do escoamento pode ser o inverso. (4) A discriminação roda 2 execuções pareadas (4 simulações EPANET): a referência é calculada nas duas e conferida entre si. Foi mantida porque serve de verificação cruzada e custa ~0,2 s. Ratificação: PND-023.
- **Code review (2026-11-10, `93d6e2f`):** `evaluate_virtual_sensor` avalia só o ponto pedido; antes chamava `evaluate_sensors` e ranqueava os 209 pontos da rede para devolver um. A regra, os limiares e o resultado não mudaram.

### DEC-031: Navegação por seções, cobertura de sensores e composição do envio de equipes

- **Data:** 2026-11-10; pedido do usuário (“tem que parecer mais como um aplicativo, com um lugar para selecionar as seções no canto”; seções de onde instalar sensores e de para onde enviar equipes).
- **Status:** Provisória — aguarda ratificação do PO. Implementada na branch `feature/ui-secoes-app` (base `feature/ui-direcao-a`).
- **Navegação:** `st.navigation` no menu lateral com três seções: (1) **Centro Operacional** — tudo o que existia (Tela 1 e a Tela 2 aberta por “Simular intervenção a partir deste instante”), página padrão; (2) **Instalar sensores** (título da página: “Onde instalar sensores”); (3) **Envio de equipes**. Logotipo e rodapé compacto com o estado da reprodução (“Ao vivo · amostra N”, “Pausada · amostra N”). Os widgets da seção 1 passaram de `persist_state="page"` para `"session"`: com várias páginas, “page” descarta o valor na troca de seção (reprodução, dataset, chave ao vivo, camada F07 e listas voltariam ao padrão). Numa página só o comportamento é o mesmo. As seções 2 e 3 usam o contexto da sessão (`ui/section_context.py`); abertas direto, usam `live_monitor.default_replay` e o primeiro dataset visível, como a seção 1, e guardam o snapshot nas mesmas chaves para que “Ver no Centro Operacional” mostre o mesmo instante.
- **Seção 2 — regra de cobertura (heurística declarada, não otimização nem modelo treinado):** a partir da amostra exibida (`capture_origin`), até 8 hipóteses de vazamento de 10 L/s com horizonte de 6 h: os trechos candidatos da área de busca da avaliação agendada exibida (até 4) e, em seguida, as primeiras tubulações do ranking F07 do snapshot exibido, sem repetir. Trecho que não aceita vazamento hipotético fica de fora com motivo. Cada hipótese é “sem evento × vazamento” (modalidade detecção da F06, uma execução pareada WNTR/EPANET). Um ponto (junção → pressão; tubulação → vazão) detecta a hipótese quando o maior |Δ| no horizonte atinge o limiar do instrumento da DEC-030 (0,5 mca / 1,0 L/s, com os pisos). Cobertura = hipóteses detectadas; ordem por cobertura, depois maior |Δ|/limiar, vazão antes de pressão e identificador. Mostram-se os 10 primeiros com cobertura ≥ 1. Cálculo só no botão “Calcular”; o resultado fica na sessão por (reprodução, dataset, amostra, hash) e só o resumo por ponto é guardado. Medido: ~4 s para 8 hipóteses no AppTest e ~7–15 s no navegador (amostras 67–126). Limitações exibidas: ranking ponto a ponto (coberturas não se somam), hipóteses só de vazamento, dados sintéticos e limiar assumido.
- **Seção 3 — composição (sem regra nova):** duas listas separadas. **Agora** vem da avaliação agendada gravada até a amostra exibida (DEC-029). “Acionar equipe técnica” ou “Atenção do operador” vira uma ordem de verificação na área de busca: nó, trechos candidatos, km, queda truncada e a recomendação gravada, com o aviso “verificação em campo, não vazamento confirmado”. “Monitorar” ou indisponível: sem envio urgente. Avaliação de amostra posterior à exibida nunca é usada. **Planejado** mostra as 5 primeiras tubulações do ranking F07 v2 com ação curta: “Cadastro ou inspeção exploratória em campo” quando a incerteza é alta ou indeterminada; senão “Inspeção preventiva no próximo ciclo”, “Observação e completar o cadastro” ou “Inspeção de rotina”, nas mesmas condições da recomendação do `priority_service`. A recomendação completa fica no title. Não há cadastro de equipes: nenhum nome de equipe, tempo de deslocamento ou recurso é exibido. Nada é gravado.
- **Layout (pedido de 10/11, “sem espaços gigantes em branco”):** a evolução do trecho foi para baixo do mapa e o aviso de resultado pendente da Tela 2 foi para a coluna da revisão. O menu tem 244 px e as margens laterais são menores. Diferença de altura entre colunas a 1440 px, antes → depois: seção 1 918 → 44 px; seção 2 243 → 4 px; seção 3 1.222 → 72 px; Tela 2 128 → 8 px (`implement/reports/ui-secoes-app.md`).
- **Sem nova dependência:** Streamlit 1.67 (`st.navigation`, `st.logo`), WNTR e Plotly já pinados.

### DEC-032: Provedor em nuvem (Groq) para o assistente F09, com LLM local e modo roteirizado atrás de configuração

- **Data:** 2026-11-10; decisão do usuário (“quero o assistente com a API da Groq, não Ollama local”).
- **Status:** Provisória — aguarda ratificação do PO (PND-026). Implementada na branch `feature/f09-assistente-ia` (serviço; a interface fica em `feature/f09-assistente-ui`).
- **Contexto:** a DEC-010 escolheu Ollama/Nemotron 3 Nano 4B local por privacidade e soberania dos dados, e a spec F09 (§7) deixa fora do escopo a operação em nuvem externa com dados sigilosos sem aprovação de segurança da concessionária. O Ollama não está instalado nesta máquina (instalação aguarda autorização) e o usuário pediu um provedor com tool calling já disponível.
- **Decisão:** o provedor padrão do assistente passa a ser a **Groq**, pela API de chat compatível com OpenAI (`POST {AQUAGRAPH_LLM_URL}/chat/completions`, `Authorization: Bearer`, `tools` no formato function calling e `tool_choice: "auto"`), modelo padrão `openai/gpt-oss-120b`. O `OllamaClient` (DEC-010) continua implementado e é escolhido por `AQUAGRAPH_LLM_PROVIDER=ollama`. O `ScriptedClient` (palavras-chave, sem rede) é a degradação e o cliente dos testes. Configuração por variáveis de ambiente e por um `.env` na raiz (ignorado pelo Git, lido sem sobrescrever o ambiente); `AQUAGRAPH_ASSISTANT` é `off` por padrão, para que enviar dados à nuvem seja sempre uma opção explícita.
- **Segurança da credencial:** a chave nunca é impressa, registrada, devolvida pela configuração (`has_key` apenas), guardada no objeto do cliente nem incluída em mensagens de erro (categorias fixas: tempo esgotado, conexão recusada, HTTP 401/429/5xx, JSON inválido). As respostas gravadas para teste guardam só o corpo JSON.
- **Consequências:**
  1. Com a Groq ligada, o contexto da tela (amostra, nível, motivo, recomendação, nó, área de busca, Top F07, notificações, avisos) e os resultados das ferramentas de leitura (cadastro, hidráulica da amostra e notas de campo do trecho consultado) **saem da máquina** para o provedor. Hoje são dados sintéticos (Net3 simulada e cadastro mock); com dados reais de concessionária, este caminho exige aprovação de segurança e da concessionária (spec F09 §7, PND-004, PND-028).
  2. Sem rede, sem chave, com o assistente desligado ou com falha do provedor, o assistente responde no modo roteirizado e a aplicação segue igual (CA-011). Após falha de disponibilidade, o serviço não tenta o provedor por 60 s.
  3. As regras invioláveis não dependem do provedor: allowlist com JSON Schema e ids reais, ferramentas de interface só com pedido do operador, `guard` contra números de pressão/vazão futura (CA-012), `<dados>` com escape e descarte do texto do modelo que tenta agir sem pedido (CA-013). Nada grava no banco nem executa simulação.
  4. O AGENTS.md (§4, “LLM Local: Ollama”) e o plan/deployment F09 continuam descrevendo o alvo da DEC-010; esta decisão os complementa enquanto for provisória.
- **Medido (2026-11-10, chamada real curta, dados sintéticos):** `openai/gpt-oss-120b` respondeu “Olá” em 1,5–3,3 s sem ferramenta e “Selecione o trecho 121 no mapa” em 2,7–4,9 s com chamada de ferramenta (`selecionar_trecho`, duas rodadas). Não é homologação (PND-029).
- **Sem nova dependência:** `requests` e `jsonschema` já estão pinados no `requirements.txt`; o `.env` é lido pela biblioteca padrão.
- **Pendências:** PND-026 (ratificação), PND-027 (persistência de leitura de notificações por operador), PND-028 (privacidade e termos do provedor), PND-029 (homologação do modelo com tool calling).

### DEC-033: Demonstração mobile da equipe de campo (“Enviar equipe” e “Chamado ativo” no celular)

- **Data:** 2026-11-11; pedido do usuário (“na parte de liberar equipes, cada chamada deve ter um botão ‘enviar equipe’, e no celular vai aparecer um pop up em cima dizendo ‘chamado ativo’, e ficar na tela também”).
- **Status:** Provisória — aguarda ratificação do PO (PND-030). Implementada na branch `feature/mobile-equipes` (base `feature/f09-assistente-ia`).
- **Decisão:** cada destino da seção 3 (Agora e Planejado) ganha **Enviar equipe**. O envio grava um *chamado* (id `CH-NNNN`, destino, prioridade, local, motivo, ação, trechos, nó, amostra) em um arquivo JSON local (`implement/data/runtime/campo/chamados.json`, ignorado pelo Git; trava por arquivo e gravação atômica). Um servidor pequeno (`tools/demo_celular.py`, `http.server` da biblioteca padrão, porta 8765) entrega a página do celular e a API: `GET /api/estado` e `POST /api/chamados/<id>/etapa`. O celular consulta a cada 1,5 s. Chamado novo mostra um aviso que desce do topo (vibração; som opcional após um toque) e depois uma faixa fixa **Chamado ativo** que fica na tela enquanto houver chamado aberto. A equipe avança as etapas (recebido → a caminho → no local → concluído, só para a frente; concluir pede dois toques), e a etapa volta ao cartão da central em até 3 s (`st.fragment`). A central pode cancelar. O mesmo destino não abre um segundo chamado enquanto o primeiro estiver aberto, e ids nunca são reaproveitados.
- **Por que assim:** mesmo padrão do projeto CapVivo do usuário (página web servida na rede local e consulta periódica), sem app nativo, loja ou serviço de push. Um arquivo local evita uma migração nova no PostgreSQL para estado de demonstração. O servidor é separado do Streamlit para que a exposição na rede local seja um passo explícito (só ele escuta em `0.0.0.0`; o Streamlit continua em `127.0.0.1`).
- **Limites (exibidos na tela):** dados sintéticos Net3; não há cadastro de equipes nem roteirização, e o celular não autentica ninguém: quem estiver no mesmo Wi-Fi e souber o endereço abre a página e avança etapas. Sem HTTPS na rede local, o navegador não permite notificação do sistema nem manter a tela acesa: o aviso é dentro da página aberta. Não é sistema de despacho real nem validação operacional.
- **QR code:** gerado no navegador pela biblioteca `qrcodejs` carregada do cdnjs no popover “Abrir no celular” (o endereço não é enviado a serviço externo). Sem a internet, o endereço aparece em texto.
- **Sem nova dependência Python:** `http.server`, `json`, `socket` e `urllib` da biblioteca padrão; Streamlit já pinado.

### DEC-034: Modos Conversar e Agir no assistente F09

- **Data:** 2026-11-11; pedido do usuário (“um botão em cima de onde digita a mensagem, ‘Agir’ ou ‘Conversar’; no modo conversar a IA apenas responde sobre o site de acordo com os dados; no modo agente faz o que faz agora”).
- **Status:** Provisória — complementa a DEC-032; aguarda ratificação do PO (PND-026).
- **Decisão:** seletor de dois segmentos logo acima da caixa de mensagem do painel. **Conversar** é o padrão: o serviço oferece ao modelo só as ferramentas de leitura (`consultar_trecho`, `avaliacao_atual`, `historico_niveis`), acrescenta ao prompt de sistema a instrução do modo e recusa no `ToolRegistry` qualquer ferramenta de interface. O painel também descarta ações de tela nesse modo (dupla barreira). Pedido de ação, ou de pressão futura, recebe a orientação de trocar para Agir, e o rascunho de cenário automático da CA-012 não é oferecido. **Agir** mantém o comportamento anterior: leitura e ações de tela só quando o operador pede. As sugestões rápidas mudam com o modo (perguntas de leitura em Conversar). O modo vale para a sessão do navegador.
- **Verificado (2026-11-11, Groq real, dados sintéticos):** “Selecione o trecho 121 no mapa” em Conversar → resposta orientando o modo Agir, sem ação; em Agir → “↳ selecionou trecho 121”.
- **Sem nova dependência:** `st.segmented_control` do Streamlit já pinado.
- **Enviar equipe pelo assistente (2026-11-11, pedido do usuário):** nova ferramenta de interface `enviar_equipe` (só no modo Agir e só com pedido explícito — “envie/mande uma equipe…”, “abra um chamado…”; “acionar equipe” não autoriza, porque é o rótulo do nível e aparece nos resumos). Destino: `ocorrencia`, um nó ou trecho da área de busca, ou um trecho da lista planejada. A interface aplica pelo mesmo caminho do botão “Enviar equipe” (`dispatch_panel.send_to_field`: mesmos destinos da seção 3 na amostra exibida, mesmo chamado da DEC-033); destino fora da seção é recusado e aparece na resposta. Verificado com a Groq real: “Envie uma equipe para o trecho 101” → `CH-0006` gravado e “Chamado ativo” no celular.
