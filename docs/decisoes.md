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
- **Provisória — aguarda ratificação do PO:** Assunto reservado ao PO, ou formalização técnica, adotado pela DEC-019 conforme a resolução recomendada pelo verificador cruzado. Inclui todo item que toque uma das 28 decisões do PO, mesmo quando a escolha veio do usuário; nesse caso o status cita a origem ("adotada pela decisão N do usuário"). Vale até o PO marcar "Aceita" ou "Rejeitada".
- **Decisão do usuário/colaborador:** Reservado ao que é só local a esta execução, decidido pelo colaborador em 2026-11-02 (decisões 1–7): a política de provisórias (DEC-019), o caminho do venv nesta máquina, a instalação e o uso do PostgreSQL e do Ollama nesta máquina e a cadência de commits e de push.

Quando uma DEC mistura os dois status, cada item indica o seu (DEC-019, item 2).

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
- **Atualização (2026-11-02):** Local do venv conforme DEC-025 (fora de pastas sincronizadas; `.venv` não usado); dependências e pins conforme DEC-027 (`implement/requirements.txt` + lock).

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
- **Atualização (2026-11-02):** Caminho `implement/src/ui/` (DEC-024); bibliotecas de visualização pydeck/altair, já dependências do Streamlit (DEC-027); mapa esquemático (DEC-029); nomes das telas conforme DEC-051.

### DEC-006: Estratégia de Persistência no MVP
- **Status:** Proposta Técnica (Reversível)
- **Responsável:** Equipe Técnica
- **Data:** 2026-10-29
- **Contexto:** Armazenamento das entidades e resultados na Etapa A.
- **Decisão:** Utilização de `DataStore` em memória com carga/salvamento em arquivos estruturados JSON e GeoJSON.
- **Justificativa:** Dispensa setup de SGDB, simplifica o reset de cenários em demonstrações e facilita versionamento dos mocks no Git. A transição para SQLite ou PostgreSQL nas Etapas B/C será transparente por trás da interface de persistência.
- **Consequências:** Persistência leve e portátil para o MVP.
- **Atualização (2026-11-02):** **Substituída** quanto à persistência operacional pela DEC-013, DEC-018 e DEC-040; o `DataStore` em memória continua para testes e validação de importação.

### DEC-007: Sistema Geodésico de Referência (CRS)
- **Status:** Proposta Técnica (Reversível)
- **Responsável:** Equipe Técnica
- **Data:** 2026-10-29
- **Contexto:** Unificação de coordenadas geográficas de diferentes cadastros GIS.
- **Decisão:** Armazenamento interno padronizado em WGS84 (`EPSG:4326`) em formato GeoJSON. Projeções métricas locais (como SIRGAS 2000 UTM) serão utilizadas apenas em funções de cálculo de distâncias físicas quando necessário.
- **Atualização (2026-11-02):** WGS84 vale para dados georreferenciados (Etapa C). Redes sem CRS usam `Setor.sistema_coordenadas = "ESQUEMA:<setor>"` (DEC-029).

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
- **Atualização (2026-11-02):** Implementação no MVP conforme DEC-047: RF sobre base sintética rotulada "não validada"; sobrevivência adiada (PND-022); dependência scikit-learn decidida provisoriamente (DEC-027/DEC-047); a elegibilidade da base real (PND-011) continua aberta.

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
- **Atualização (2026-11-02):** Endpoint e modelo configuráveis (DEC-050); instalação só com nova confirmação do usuário.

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
- **Atualização (2026-11-02):** Desenho funcional mantido; o APScheduler 3.x desta DEC fica fixado em 3.11.3 (DEC-027). As demais bibliotecas de banco (SQLAlchemy, psycopg, Alembic) não vêm desta DEC: estão na DEC-027 (provisória), a partir de `docs/implantacao.md` §3. O relógio do replay libera amostras por tarefa `liberacao_replay` registrada pelo agendador (DEC-041). Implantação: artefatos preparados sem execução (DEC-053).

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
- **Atualização (2026-11-02):** Detalhes do contexto único conforme DEC-028.
### DEC-017: Configuração do relógio de demonstração Net3
- **Status:** Aceita — configuração aprovada pelo Product Owner; implementação operacional pendente.
- **Responsável:** Helcio Nogueira.
- **Data:** 2026-11-01.
- **Decisão:** 1 hora simulada equivale a 1 minuto real (60 segundos reais), fator de aceleração 60. Amostras horárias, consulta a cada segundo, pausa/retomada explícitas e término sem reinício automático.
- **Semântica:** Amostra zero no início; cada amostra seguinte vence após 60 s de tempo ativo. Pausa não consome tempo; consulta não avança o cursor. Nova reprodução exige novo ID.
- **Rastreabilidade:** contracts/replay-temporal.md descreve os arquivos de preparação, relógio e esquema PostgreSQL registrado antes da implementação da liberação.
- **Limites:** Aprovar o relógio não implementa PostgreSQL, agendador, worker ou replay operacional. O núcleo isolado e arquivos completos não substituem essa integração.
- **Impactos:** PND-018 resolvida quanto à configuração; PND-017 permanece pendente de implementação e validação transacional no PostgreSQL. Nenhuma dependência ou contrato de entidade existente é alterado.
- **Atualização (2026-11-02):** Vocabulário de persistência, tick como tarefa e estados de falha conforme DEC-041; controles conforme DEC-042.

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
- **Atualização (2026-11-02):** Segunda instância de desenvolvimento na máquina do colaborador, com evidência separada (DEC-026).

> **DEC-019 em diante — série de decisões provisórias (registrada em 2026-11-02).** Texto copiado de
> `docs/plano/01-decisoes.md` (§1.3) nas tarefas T00-03 (governança e fundação: DEC-019..DEC-027 e DEC-040),
> T00-04 (dados, domínio e replay) e T00-05 (features, UI e escopo). O status de cada item segue a §1 deste
> documento; quando uma DEC mistura status, cada item indica o seu. Nestas entradas, "cap. N" designa o
> capítulo `docs/plano/0N-*.md` do plano mestre ([PLANO_MESTRE.md](../PLANO_MESTRE.md)), e os caminhos `src/…`
> e `tests/…` são relativos a `implement/` (DEC-024). Os parâmetros numéricos provisórios ficam em
> `implement/config/regras-v1.toml` (DEC-019). O mapa de reversão (commits e arquivos por DEC) está na §9 do
> `PROJECT_STATE.md`. Os números faltantes não estão vagos nem foram descartados: as DEC-028..DEC-039 entram
> na T00-04, entre a DEC-027 e a DEC-040, e as DEC-041..DEC-053, nas T00-04 e T00-05.

### DEC-019: Política de decisões provisórias

- **Chave:** `politica-provisorias`
- **Status:** Decisão do usuário/colaborador (decisão 1 de 2026-11-02).
- **Responsável:** proposta do executor (agente de implementação no Papel 1), por autorização do colaborador.
- **Data:** 2026-11-02.
- **Ratificação:** Helcio Nogueira (PO).
- **Contexto:**
  - 28 decisões reservadas ao PO bloqueiam o código (cruzamento §5–§6).
  - AGENTS.md §1.3 manda registrar o bloqueio e seguir com tarefas independentes.
  - `docs/coordenacao-agentes.md` §10 proíbe resolver pendências "por inferência silenciosa".
  - O PO não participa desta execução (C-30).
- **Decisão:**
  1. Toda decisão reservada ao PO de que o plano precise é adotada como **provisória**, seguindo a resolução recomendada pelo verificador cruzado (`cruzamento.md` §3). Cada uma vira uma DEC própria em `docs/decisoes.md`, com status "Provisória — aguarda ratificação do PO". Um registro explícito, rastreável e reversível não é inferência silenciosa.
     - **Desvio da resolução recomendada.** Quando uma DEC desta série se afasta dela, mesmo só na forma, a DEC traz o item "Desvio da resolução recomendada (C-xx)", com justificativa e custo de reversão. O desvio entra na lista à parte da PND-020 (`docs/plano/01-decisoes.md` §1.6), para decisão do PO e ciência do usuário. Hoje há três: C-07 (DEC-030), C-08 (DEC-031) e C-22 (DEC-045).
  2. A §1 de `docs/decisoes.md` passa a ter mais dois status: "Provisória — aguarda ratificação do PO" e "Decisão do usuário/colaborador".
  3. **Reversibilidade obrigatória:**
     - (a) Parâmetros numéricos provisórios ficam só em `implement/config/regras-v1.toml`. O arquivo é lido por `src/config.py` (`carregar_regras`) com `tomllib` (biblioteca padrão); cada versão é um arquivo novo `regras-vN.toml`, com `versao_regras` igual ao nome, e cada parâmetro é comentado com a sua DEC.
     - (b) Textos de UI ficam só em `src/ui/components/textos.py` (DEC-051).
     - (c) As mudanças de contrato são marcadas como "v2 provisória", com uma tabela mudança → DEC (DEC-032).
     - (d) **Mapa de reversão.** Todo commit cita na mensagem as DECs que implementa (campo "Contrato/decisões", cap. 5 §5.11.3), e o §9 do `PROJECT_STATE.md` mantém, por DEC, os commits e os arquivos que a implementam. Um commit pode implementar mais de uma DEC: os passos de contrato agrupam mudanças por entidade (DEC-032). Reverter uma DEC rejeitada é, portanto, um **commit de correção** guiado por esse mapa; `git revert` só se usa em commit sem dependentes (CT-01).
     - (e) Toda DEC traz a seção "Como reverter".
  4. **Fora da política** (exigem autorização específica):
     - deploy em VPS, domínio, provedor e backups externos (PND-012/013/014);
     - instalação do Ollama/Nemotron (nova confirmação do usuário — DEC-050);
     - dados reais (Etapa C, PND-004);
     - merge ou push na `main`;
     - sobrescrita de evidência do PO.

     A **PND-011 continua aberta quanto à elegibilidade da base real**: a F07 roda sobre base sintética rotulada (DEC-047), o que não a resolve. Só a parte "dependência scikit-learn" fica decidida, e provisoriamente (DEC-027/DEC-047).
  5. **Ratificação.** O PO muda o status para "Aceita" ou "Rejeitada". Se rejeitar, o executor segue o "Como reverter" e registra uma DEC substituta. O `PROJECT_STATE.md` mantém a tabela "Decisões aguardando ratificação" (DEC, chave, impacto se rejeitada).
  6. Critério verificado sob decisão provisória é relatado como **"Verificado sob DEC provisória"**; quando a evidência vem da Net3 simulada ou de dados sintéticos, também como **"Verificado em demonstração"** (vocabulário da DEC-023).
- **Alternativas consideradas:**
  - Aguardar o PO: bloqueia todo o MVP.
  - Decidir sem registrar: viola AGENTS.md §2.4 e a coordenação §10.
  - Escolher sempre a opção mais conservadora: às vezes é impossível de implementar (ex.: exigir WGS84 de uma Net3 sem CRS).
- **Consequências:** o plano avança. O risco de retrabalho fica limitado aos itens rejeitados, e reunir todos os parâmetros num só lugar facilita a auditoria.
- **Artefatos afetados:**
  - `docs/decisoes.md` §1 e §2;
  - `docs/pendencias.md` (PND-020, `docs/plano/01-decisoes.md` §1.6);
  - `PROJECT_STATE.md`;
  - novos (tarefa T00-17): `implement/config/regras-v1.toml`, `src/config.py` e o teste `tests/test_config.py`, que garante que todo parâmetro lido existe e tem o tipo esperado.
- **Como reverter:** suspender as DECs provisórias não ratificadas e voltar ao modo "bloqueio registrado" (AGENTS.md §1.3) nos itens afetados.

### DEC-020: Papel do executor, branch, commits e push

- **Chave:** `papeis-branch-push`
- **Status:**
  - Itens 3 e 4 (cadência de commits e de push): Decisão do usuário/colaborador (decisões 4 e 7).
  - Itens 1, 2 e 5–7 (papel do executor, branch de integração, suspensão do padrão de branch por tarefa, estados, IDs e propriedade): Provisória — aguarda ratificação do PO (decisão do PO nº 1), adotados pelas decisões 4 e 7 do usuário.
- **Responsável:** proposta do executor (agente de implementação no Papel 1), por autorização do colaborador.
- **Data:** 2026-11-02.
- **Ratificação:** Helcio Nogueira (PO).
- **Contexto:** C-30.
  - `docs/coordenacao-agentes.md` §11 prevê uma branch por feature, `feature/<id>-<descricao-curta>`.
  - Os estados `Planejada … Integrada` da coordenação (`:200-201`) não incluem o "Concluída" usado na §6.
  - Os IDs `TASK-012`/`US-003`/`REQ-001` de `AGENTS.md:70` e `agents/README.md:67-68` são ilustrativos.
  - A tabela de propriedade de `agents/README.md` deixa sem dono: `src/services/**`, `src/persistence/**`, `src/replay/**`, `implement/tools/**`, `implement/data/**`, `requirements.txt`, AGENTS.md, README.md e vários documentos.
  - Os documentos só tratam de Copilot e Codex.
- **Decisão:**
  1. **Executor único.** Um agente de implementação, operado pelo colaborador, acumula os Papéis 1–5 de `agents/README.md`. Em cada relatório de entrega (formato do AGENTS.md §4) ele declara o papel exercido.
     - **Pode:** especificar (como provisório), implementar, testar, commitar e publicar a branch de integração.
     - **Não pode:** fazer merge ou push na `main`, fazer deploy, instalar o Ollama sem nova confirmação, alterar dados reais, apagar trabalho existente ou sobrescrever evidência do PO.
  2. **Branch única:** `feature/mvp-aquagraph`, criada a partir da `main` em `0e6d380`. Não há branch por tarefa nesta execução: o padrão da coordenação §11 fica suspenso. A integração na `main` só acontece por PR revisado pelo PO.
  3. **Commits atômicos.** Uma tarefa vira um commit, com código, testes, documentação e `PROJECT_STATE.md` juntos.
     - Mensagem: `<tipo>(<escopo>): <ID-da-tarefa> <resumo em pt-BR>`, com tipos `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `build`, `data` ou `style`. Exemplo: `feat(F05): T05-02 adaptador WNTR executa cenários`.
     - Pré-condição: suíte `unittest` verde (comando na DEC-024).
     - Rodapé de coautoria conforme a instrução vigente do ambiente.
  4. **Push:** `git push origin feature/mvp-aquagraph`, só ao fim de um marco verificado (suíte verde, CAs do marco com evidência e `PROJECT_STATE.md` atualizado). Nunca `--force`; nunca na `main`.
  5. **Estados de tarefa:**
     - `Planejada`, `Pronta`, `Em execução`, `Bloqueada`, `Em revisão`;
     - `Concluída`: commit feito com os testes da tarefa verdes;
     - `Verificada`: CAs com evidência registrada;
     - `Integrada`: publicada no remoto ao fim do marco.
  6. **IDs canônicos** são os já em uso: RF-, RNF-, CA-, DEC-, PND-, Txx-yy, TNET3-xx, TOP-xx. Os exemplos `TASK-012`/`US-003`/`REQ-001` são apenas ilustrativos. Tarefas novas recebem ID no backlog do `PLANO_MESTRE.md`.
  7. **Propriedade.** Esta tabela completa `agents/README.md` §"Resumo de Propriedade"; os caminhos `src/**` de lá passam a ser lidos como `implement/src/**`.

| Caminho (novo ou sem dono) | Papel responsável |
|---|---|
| `AGENTS.md`, `README.md`, `CLAUDE.md`, `PLANO_MESTRE.md`, `docs/plano/**`, `PROJECT_STATE.md`, `.github/**`, `docs/arquitetura.md`, `docs/architecture/**`, `docs/requirements.md`, `docs/coordenacao-agentes.md`, `docs/development.md`, `docs/design/**` | 1 — Especificação e Produto |
| `implement/src/persistence/**`, `implement/src/replay/**`, `implement/src/config.py`, `implement/src/bootstrap.py`, `implement/src/observabilidade.py`, `implement/migrations/**`, `implement/alembic.ini`, `implement/config/**`, `implement/data/**`, `implement/tools/**` (inclui `tools/mockgen/`), `docs/dados.md`, `docs/implantacao.md`, `deploy/**`, `implement/requirements*.txt` (aprovação do Papel 1) | 2 — Dados e Integração |
| `implement/.streamlit/**` | 3 — Interface |
| `implement/src/tasks/**`; módulos analíticos de `implement/src/services/**` (`simulation_service.py`, `sensor_evaluation.py`, `priority_service.py`) | 4 — Simulação e Análise |
| Módulos de consulta, integração e campo de `implement/src/services/**` (`network_query.py`, `alert_service.py`, `integration_service.py`, `field_result_service.py`) | 2 — Dados e Integração |
| `implement/reports/**`, `docs/auditoria.md` | 5 — Validação |

- **Alternativas consideradas:**
  - Branch por tarefa: overhead sem revisor paralelo; o usuário preferiu branch única.
  - Push a cada commit: publica estados intermediários.
  - Push só no final: risco de perder trabalho.
- **Consequências:** histórico linear e revisável, com um único PR para a `main`, revisado pelo PO. Exercer um papel por vez reduz edições concorrentes (AGENTS.md §2.6).
- **Artefatos afetados:**
  - `CLAUDE.md` (já reflete os itens 2–4);
  - `docs/coordenacao-agentes.md` §6, §8 e §11 (nota "suspenso nesta execução — DEC-020");
  - `agents/README.md` (propriedade e IDs);
  - `AGENTS.md` §4 (nota sobre IDs);
  - `PROJECT_STATE.md`.
- **Como reverter:** criar branches por marco ou feature a partir de `feature/mvp-aquagraph`. O vocabulário antigo de estados é subconjunto do novo.

### DEC-021: Registro canônico de decisões

- **Chave:** `registro-decisoes-canonico`
- **Status:** Provisória — aguarda ratificação do PO, adotada pela decisão 1 do usuário (DEC-019). C-28 não pede decisão de produto; a ratificação aqui é só formal.
- **Responsável:** proposta do executor (agente de implementação no Papel 1), por autorização do colaborador.
- **Data:** 2026-11-02.
- **Ratificação:** Helcio Nogueira (PO).
- **Contexto:** C-28.
  - `docs/architecture/decisions/README.md` diz "None yet", usa estados em inglês e traz um template de ADR.
  - `docs/development.md:7` manda "Record consequential decisions in an ADR".
  - Isso contradiz o `docs/decisoes.md` (DEC-001..018), exigido pelo AGENTS.md §5 e chamado de "ADRs" em `docs/architecture/SDD.md:119`.
  - `docs/testing.md` e `docs/development.md` são modelos genéricos em inglês ("Draft", "TBD").
- **Decisão:**
  1. **Registro único.** `docs/decisoes.md` é o único registro de decisões, numerado `DEC-NNN` em sequência e sem reutilização. Uma DEC substituída mantém o texto e recebe a nota "Substituída por DEC-NNN" ou "Atualização (DEC-NNN)".
  2. **Pasta de ADRs aposentada.** `docs/architecture/decisions/` deixa de ser usada. O README da pasta recebe o aviso "Não usado — registro canônico em `docs/decisoes.md` (DEC-021)". `0000-template.md` permanece; nada é apagado.
  3. **Documentos de processo reescritos.** `docs/development.md` e `docs/testing.md` passam a descrever, em pt-BR, o processo real:
     - venv e comandos (DEC-025);
     - `unittest` (DEC-027);
     - rastreio CA → teste pelo decorador `@rastreia("CA-…", "<tarefa>")` de `tests/apoio.py`, lido por `tools/matriz_ca.py` (cap. 2 §2.8.3);
     - teste de conformidade contrato ↔ `models.py` (DEC-032);
     - testes de PostgreSQL pulados com motivo explícito quando o servidor estiver parado (DEC-026).
  4. **Formato.** Novas DECs seguem a §1.2 de `docs/plano/01-decisoes.md`: **Chave(s)**, **Status**, **Contexto** (C-xx, PND-xxx, nº da decisão do PO no cruzamento §5, documentos), **Decisão** (concreta e com parâmetros), **Alternativas consideradas**, **Consequências**, **Artefatos afetados** (arquivos e tarefas) e **Como reverter**.
- **Alternativas consideradas:**
  - Migrar para ADRs `0001-…`: duplicaria 18 DECs e quebraria o vínculo com o AGENTS.md.
  - Manter os dois registros: deixa ambígua a fonte de verdade.
- **Consequências:** o PO ratifica tudo num único lugar.
- **Artefatos afetados:** `docs/decisoes.md`, `docs/architecture/decisions/README.md`, `docs/development.md`, `docs/testing.md`.
- **Como reverter:** reativar a pasta de ADRs com um `0001` que aponte para `docs/decisoes.md`.

### DEC-022: Arquivo de estado, plano mestre e sincronização documental

- **Chave:** `arquivo-estado`
- **Status:**
  - Cadência (atualizar o `PROJECT_STATE.md` no commit de cada passo, item 2): Decisão do usuário/colaborador (decisão 7).
  - Itens 1–6 quanto ao local, ao conteúdo e ao dono dos arquivos de plano e de estado e à sincronização documental: Provisória — aguarda ratificação do PO (decisão do PO nº 28), adotados pela decisão 7 do usuário.
- **Responsável:** proposta do executor (agente de implementação no Papel 1), por autorização do colaborador.
- **Data:** 2026-11-02.
- **Ratificação:** Helcio Nogueira (PO).
- **Contexto:**
  - C-04: README, implantação, validação, coordenação, roadmap, auditoria e pendências declaram estados desatualizados.
  - Não existe arquivo de estado do projeto.
  - C-30.
  - O verificador sugeriu `docs/estado-projeto.md`; a convenção-âncora fixa a raiz do repositório.
- **Decisão:**
  1. **`PLANO_MESTRE.md`** (raiz) é o ponto de entrada versionado do plano e fica curto: resumo executivo, marcos e tarefas (cap. 5) e links. Arquitetura, contrato e UI ficam em `docs/plano/02-arquitetura.md`, `docs/plano/03-contrato-dados.md` e `docs/plano/04-visual-telas.md`, citados por seção. O texto das DECs fica **só** em `docs/decisoes.md`; `docs/plano/01-decisoes.md` guarda as tabelas §1.4–§1.12. Mudanças de plano entram por commit `docs(plano): …`.
  2. **`PROJECT_STATE.md`** (raiz) é o estado vivo, atualizado no mesmo commit de cada passo. Seções fixas (numeração e modelos no cap. 5, §5.11):
     - Marco atual.
     - Passo corrente pelo ID da tarefa (o commit se localiza com `git log --grep <ID>`) e hash do passo **anterior**, já conhecido; um commit não registra o próprio hash.
     - Próximo passo exato (ID, arquivos, arquivo e seção do plano, comando de verificação).
     - Bloqueios.
     - Decisões aguardando ratificação.
     - Última verificação: comando, data e resultado literal (ex.: `Ran 22 tests … OK`).
     - Ambiente: venv e PostgreSQL ligado/desligado.
     - Histórico dos últimos 10 passos.
  3. **`CLAUDE.md`** (raiz) só aponta para `PROJECT_STATE.md`, `PLANO_MESTRE.md` e `AGENTS.md` e repete as regras desta execução. Ele já existe e é coerente com esta DEC.
  4. **Dono.** O executor, no Papel 1, mantém os dois arquivos; o PO lê e ratifica.
  5. **Sincronização documental ampla**, autorizada provisoriamente e feita em tarefas documentais atômicas:
     - Fonte de verdade: o git, `docs/auditoria.md` §6 e estas DECs.
     - Documentos: `README.md`, `docs/coordenacao-agentes.md`, `docs/roadmap.md`, `docs/validacao.md`, `docs/implantacao.md`, `docs/auditoria.md`, `docs/pendencias.md`, `docs/specs/README.md`, `docs/arquitetura.md`, `docs/architecture/SDD.md`, `docs/produto.md`, `docs/dados.md`.
     - `AGENTS.md`: só correções. O segundo "## 4." passa a "## 4-A. Stack Verificada", **sem renumerar** §5 e §6, que o plano e a orquestração citam; caminhos; na stack, uma subtabela "Planejadas (DEC-027, provisória)", da qual cada pacote só passa para "Verificada" no commit que o instala e testa.
     - Regra: corrigir o estado declarado sem apagar o histórico, acrescentando "Atualizado em AAAA-MM-DD — ver DEC-0NN".
  6. **Um único estado.** A §6 de `docs/coordenacao-agentes.md` deixa de manter estado próprio e passa a apontar para `PROJECT_STATE.md`.
- **Alternativas consideradas:**
  - `docs/estado-projeto.md`: fica fora da raiz, que é o que o `CLAUDE.md` lê primeiro.
  - Estado dentro de `coordenacao-agentes.md`: mistura guia de processo com estado.
- **Consequências:** qualquer sessão retoma o trabalho pelo `PROJECT_STATE.md`. C-04, C-29, C-31, C-32 e C-39 viram tarefas documentais, sem decisão de produto.
- **Artefatos afetados:** `PLANO_MESTRE.md`, `docs/plano/**`, `PROJECT_STATE.md`, `CLAUDE.md` e os documentos do item 5.
- **Como reverter:** mover o `PROJECT_STATE.md` para `docs/` e ajustar o `CLAUDE.md`; para um plano num arquivo só, concatenar `docs/plano/*.md` no `PLANO_MESTRE.md`.

### DEC-023: Numeração canônica de CA e RF e vocabulário de status

- **Chave:** `numeracao-ca-rf`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 2), adotada pela decisão 1 do usuário (DEC-019).
- **Responsável:** proposta do executor (agente de implementação no Papel 1), por autorização do colaborador.
- **Data:** 2026-11-02.
- **Ratificação:** Helcio Nogueira (PO).
- **Contexto:** C-01 (bloqueante), C-02, C-31.
  - `docs/validacao.md` usa duas vezes os IDs CA-019..CA-022:
    - §2, de 2026-11-01: replay, isolamento da Tela 2, preparação Net3 e coerência do mock;
    - §5 + matriz, de 2026-10-30: lista operacional da implantação, CA-019..CA-036.
  - `docs/requirements.md` tem RF-012/RF-013 em dobro (§1, de 11-01, × §3, de 10-30).
  - O sentido da §2 já é usado por `contracts/replay-temporal.md:95`, `implement/src/replay/README.md`, `docs/auditoria.md`, `docs/pendencias.md` e pelo README da Net3.
- **Decisão:**
  1. CA-019..CA-022 **mantêm o sentido da §2** de `docs/validacao.md`.
  2. A lista operacional da §5 é renumerada **com deslocamento +18, mantendo a ordem**. O título da §2 passa a "CA-001 a CA-022" e o da §5, "CA-037 a CA-054".

| Antigo (§5) | Novo | Resumo |
|---|---|---|
| CA-019 | **CA-037** | Registrar tarefa, reivindicar atomicamente e não duplicar efeitos |
| CA-020 | **CA-038** | Notebook desligado: núcleo segue disponível |
| CA-021 | **CA-039** | Rotinas agendadas rodam sem navegador e sem multiplicação |
| CA-022 | **CA-040** | Reimportar lote não duplica |
| CA-023 | **CA-041** | Reinício preserva dados e reconcilia tarefas |
| CA-024 | **CA-042** | Falha de dados ≠ ausência de anomalia |
| CA-025 | **CA-043** | Simulação demorada não bloqueia; status, limite e tentativas |
| CA-026 | **CA-044** | Formulário de simulação funciona sem o SLM |
| CA-027 | **CA-045** | Desconectar o notebook não cancela tarefa aceita |
| CA-028 | **CA-046** | Assistente indisponível é informado sem bloquear |
| CA-029 | **CA-047** | Endpoint Ollama privado, com autenticação, timeout e concorrência |
| CA-030 | **CA-048** | PostgreSQL não exposto |
| CA-031 | **CA-049** | Resultados registram dados, janela, rede, modelo e versões |
| CA-032 | **CA-050** | Backup restaurado inclui banco e artefatos |
| CA-033 | **CA-051** | Fonte simulada no servidor sinaliza esgotamento |
| CA-034 | **CA-052** | Repetição de cenário preserva a identificação da reprodução |
| CA-035 | **CA-053** | Consumo de recursos medido |
| CA-036 | **CA-054** | VPS, domínio, início, retenção e RPO/RTO registrados |

  3. **RF.** Os RF de 11-01 da §1 de requirements.md recebem números novos; os da §3 permanecem.

| Antes | Depois | Sentido e CA |
|---|---|---|
| RF-012 (§1) | **RF-016** | Reproduzir estados hidráulicos preparados → CA-019 |
| RF-013 (§1) | **RF-017** | Executar cenários isolados na Tela 2 → CA-020 |
| RF-012 (§3) | RF-012 (mantido) | Experimentos Net3 reproduzíveis → CA-017, CA-021 |
| RF-013 (§3) | RF-013 (mantido) | Ferramentas autorizadas do assistente → CA-018 |
| RF-014 → CA-019 operacional | RF-014 → **CA-037** | Tarefas persistentes |
| RF-015 → CA-020 operacional | RF-015 → **CA-038** | Núcleo sem notebook |

  4. **Rastreio dos CAs da §2:**
     - CA-019 → RF-016, RNF-013, RNF-014, DEC-015, DEC-017 (spec F11, DEC-041);
     - CA-020 → RF-017, RNF-008, DEC-015 (F05);
     - CA-021 → RF-012, RNF-007, RNF-013;
     - CA-022 → RF-001, RF-007, RNF-003, RNF-013.

     A matriz ganha as linhas de CA-021, CA-022 e CA-037..CA-054. TOP-01 passa a CA-037 e TOP-02, a CA-038.
  5. **Seções de `docs/requirements.md`:** 1 RF, 2 RNF, 3 Requisitos adicionais (RF-009..RF-017), 4 Escopo temporal.
  6. **Vocabulário único de status** (requisitos e CAs):
     - `Especificado`;
     - `Em implementação`;
     - `Implementado — não verificado`;
     - `Verificado` (evidência registrada);
     - `Verificado sob DEC provisória`;
     - `Verificado em demonstração (Net3 simulada + dados sintéticos) — não é validação operacional`: **obrigatório** para todo CA cuja evidência venha da Net3 simulada ou dos mocks, o que, no MVP, é quase todo CA de produto (AGENTS.md §2.10; `docs/validacao.md` §4). Combina com o anterior quando houver DEC provisória;
     - `Planejado — depende de autorização` (ex.: VPS);
     - `Bloqueado — <motivo>`.

     Nenhum documento usa "validado" ou "validação" para resultado de demonstração sem essa ressalva (checagem na T00-15 e na T00-16).

     Os valores atuais "Aceito", "Especificado; não implementado/não verificado/implementação ausente" passam a `Especificado`. O status de "Pendente de artefato Net3" (RF-012) será revisto pela tarefa documental com base nas evidências TNET3-02/03.
  7. Nenhum teste é rastreado a CA-019..CA-022 antes do commit da renumeração.
- **Alternativas consideradas:**
  - Renumerar a §2: quebraria referências já em código e evidências.
  - Sufixos (CA-019a/b): frágil e difícil de ler.
- **Consequências:** `docs/implantacao.md` §9 passa de "CA-019–036" para "CA-037–054", e a F05 passa a citar RF-017.
- **Artefatos afetados:** `docs/validacao.md`, `docs/requirements.md`, `docs/implantacao.md`, `docs/specs/README.md`, `docs/specs/F05-comparacao-cenarios/spec.md`, `docs/auditoria.md`, `docs/pendencias.md`.
- **Como reverter:** as tabelas de/para acima permitem renumerar de volta de forma mecânica.

### DEC-024: `implement/` como raiz Python

- **Chave:** `raiz-codigo`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 3), adotada pela decisão 1 do usuário (DEC-019).
- **Responsável:** proposta do executor (agente de implementação no Papel 1), por autorização do colaborador.
- **Data:** 2026-11-02.
- **Ratificação:** Helcio Nogueira (PO).
- **Contexto:**
  - C-03: o código real está em `implement/src` e `implement/tests`, mas AGENTS.md:100, DEC-005, `agents/README.md`, `docs/specs/README.md:40` e todos os tasks.md citam `src/` e `tests/` na raiz.
  - Os imports usam `from src…` com cwd = `implement/` (`data_store.py:10`, testes).
  - Problema P7 do ambiente: os testes só rodam a partir de `implement/`.
- **Decisão:**
  1. **`implement/` é a raiz Python.** Caminhos `src/…` e `tests/…` das specs, planos, tasks e de `agents/README.md` são relativos a ela. Para não reescrever cada linha, os tasks.md ganham uma nota no topo: "caminhos relativos a `implement/` (DEC-024)".
  2. **Estrutura:**
     - imports `from src.<pacote> import …`;
     - testes em `implement/tests/test_*.py`, com `unittest` e sem `__init__.py` (pacotes de namespace, como hoje);
     - ferramentas em `implement/tools/`;
     - UI: entrada `implement/src/ui/app.py`, páginas em `implement/src/ui/pages/`, componentes em `implement/src/ui/components/`, tema em `implement/.streamlit/config.toml`;
     - pastas não Python: `implement/migrations/` (Alembic: `env.py`, `versions/NNNN_*.py` com SQL explícito via `op.execute` e `bootstrap/*.sql`), `implement/config/` (TOML) e `deploy/` na raiz do repositório (DEC-053).
     - `models.py` continua sendo módulo, não o pacote `src/domain/models/**` citado em `agents/README.md`; os tipos novos do contrato v2 vão para módulos irmãos em `src/domain/` (cap. 2 §2.2.3).
  3. **Comandos canônicos**, sempre a partir de `implement/`:
     - testes: `C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe -B -m unittest discover -s tests -v`;
     - UI: `C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe -m streamlit run src/ui/app.py`.

     A partir da raiz, os testes também rodam com `PYTHONPATH=implement`. Nenhum `src/` ou `tests/` é criado na raiz.
- **Alternativas consideradas:**
  - Mover o código para `src/` na raiz: perde histórico e quebra scripts que assumem `implement/`.
  - `pyproject.toml` com `pip install -e`: empacotamento desnecessário no MVP.
- **Consequências:** caminhos estáveis para todo o plano.
- **Artefatos afetados:**
  - `AGENTS.md` §4-A, a "Stack Verificada" (o segundo "## 4.", renomeado sem renumerar §5 e §6; DEC-022): "Web App Python em `implement/src/ui/`";
  - DEC-005 (nota, `docs/plano/01-decisoes.md` §1.4);
  - `agents/README.md`;
  - `docs/specs/README.md` §3;
  - `docs/specs/*/tasks.md` (nota de topo);
  - PND-002 (texto).
- **Como reverter:** `git mv implement/src src` e equivalentes, ajustando comandos. É mecânico, mas desaconselhado.

### DEC-025: venv externo ao OneDrive e Python 3.12

- **Chave:** `venv-externo`
- **Status:**
  - Item 1 quanto ao caminho do venv **nesta máquina**: Decisão do usuário/colaborador (local).
  - Regra geral do item 1 (venv fora de pastas sincronizadas) e itens 2–5: Provisória — aguarda ratificação do PO (decisão do PO nº 19, parte venv/Python), adotados pela decisão 1 do usuário (DEC-019).
- **Responsável:** proposta do executor (agente de implementação no Papel 1), por autorização do colaborador.
- **Data:** 2026-11-02.
- **Ratificação:** Helcio Nogueira (PO).
- **Contexto:** C-26.
  - DEC-002 e os comandos documentados usam `..\.venv\Scripts\python.exe` com Python 3.12.10.
  - Nesta máquina o venv fica em `C:\Users\lucas\.venvs\aquagraph`, com Python **3.12.0**.
  - O `python` do PATH é a 3.13 e não serve.
  - Problemas do ambiente:
    - P2: `pip check` não detecta a falta de `six`.
    - P10: no PowerShell 5.1, `python -c` com aspas falha.
- **Decisão:**
  1. **Local do venv.** O venv fica **fora de pastas sincronizadas**; nesta máquina, em `C:\Users\lucas\.venvs\aquagraph`. Não se usa `.venv` na raiz: o OneDrive sincronizaria milhares de arquivos e travaria arquivos em uso. O `.gitignore` já ignora `.venv/` e `venv/`.
  2. **Versão do Python.** Aceita-se qualquer 3.12.x; hoje é a 3.12.0. As ferramentas `preparation.py`/`validate_net3.py` continuam exigindo major.minor = 3.12. A diferença 3.12.0 × 3.12.10 não mudou nenhum resultado (hashes dos CSV preparados iguais — `ambiente.md` §8.2), e atualizar o patch é opcional.
  3. **Verificação de ambiente.** Nova ferramenta `implement/tools/verificar_ambiente.py`, rodada no início de cada sessão e registrada no `PROJECT_STATE.md`. Ela:
     - confere se o Python é 3.12;
     - lê os pins de `implement/requirements.txt` e compara com `importlib.metadata.version`;
     - importa `wntr`, `streamlit` e, quando estiverem fixados, `psycopg`, `sqlalchemy`, `alembic`, `apscheduler` e `sklearn`;
     - imprime um JSON e sai com código ≠ 0 se houver divergência.

     Ela complementa o `pip check`, que não detecta o caso do `six` (P2).
  4. **Comandos de terminal.**
     - Documentação: comandos com `<venv>\Scripts\python.exe`, mais uma nota com o caminho desta máquina.
     - Git Bash: `PYTHONIOENCODING=utf-8` antes do comando.
     - PowerShell: código Python em arquivos `.py`, nunca com `python -c` e aspas.
  5. Caminhos absolutos da máquina do PO (`C:\Users\helci\…`) em evidências antigas (`provenance.json`, manifestos, relatório) são históricos e não serão reescritos.
- **Alternativas consideradas:**
  - `.venv` na raiz do repositório: conflita com o OneDrive.
  - Conda ou uv: ausentes da máquina e sem justificativa.
- **Consequências:** o ambiente é reproduzível pelo lock da DEC-027, e nenhum código depende do caminho do venv.
- **Artefatos afetados:**
  - `docs/development.md` (setup);
  - `README.md` §3;
  - `implement/data/reference/net3/README.md` (comandos);
  - `docs/auditoria.md` (nota);
  - `PROJECT_STATE.md` (seção Ambiente);
  - novo: `implement/tools/verificar_ambiente.py` e `tests/test_verificar_ambiente.py`;
  - correção de `implement/tools/validate_net3.py`: hoje, com o diretório padrão já existente, o `mkdir(exist_ok=False)` fica fora do `try` e o comando termina em `FileExistsError`. Ele passará a exigir um `--output` novo e a gravar o manifesto de falha.
- **Como reverter:** recriar o venv em outro local e atualizar a seção Ambiente; o código não depende do caminho.

### DEC-026: PostgreSQL 17 de desenvolvimento nesta máquina

- **Chave:** `postgres-local`
- **Status:**
  - Item 1 (usar a instância já instalada nesta máquina): Decisão do usuário/colaborador (decisão 2).
  - Itens 2–6 (evidência separada, controle, acessos e segredos, papéis, conexões): Provisória — aguarda ratificação do PO (decisão do PO nº 19), adotados pela decisão 2 do usuário.
- **Responsável:** proposta do executor (agente de implementação no Papel 1), por autorização do colaborador.
- **Data:** 2026-11-02.
- **Ratificação:** Helcio Nogueira (PO).
- **Contexto:**
  - C-26: a DEC-018 instalou e verificou o PostgreSQL na máquina do PO; aqui não havia instância.
  - `verify_postgres_dev.ps1` grava, por padrão, em `data/environment/postgres-dev-validation.json`, arquivo versionado com a evidência do PO.
  - `postgres_dev.ps1` sempre conecta como `aquagraph_dev`, mas `replay-temporal.md` §7 exige papéis separados.
- **Decisão:**
  1. **Instância local.** Usar a instância PostgreSQL **17.11** já presente em `%LOCALAPPDATA%\AquaGraph\PostgreSQL-17.11-5`:
     - verificado em 2026-11-02: `runtime.json` (instalada às 16:04:16Z, loopback, `smoke_test: passed`, sem serviço Windows) e porta `127.0.0.1:55432` em LISTENING;
     - a instalação foi feita nesta sessão de planejamento via `implement/tools/setup_postgres_dev.ps1`;
     - parâmetros da DEC-018: banco `aquagraph_dev`, dono `aquagraph_dev` (sem superuser, createdb ou createrole), `aquagraph_admin` como superusuário só local, UTF8, UTC, SCRAM-SHA-256.
  2. **Evidência local separada.** A partir de `implement/`, rodar `powershell -File tools\verify_postgres_dev.ps1 -Output data/environment/postgres-dev-validation-lucas.json`. **Nunca** sobrescrever `postgres-dev-validation.json`. A ferramenta passa a recusar a gravação quando o destino já existir e `-Output` não for informado (tarefa de ferramenta).
  3. **Controle explícito.** O servidor é ligado e desligado só por `tools\postgres_dev.ps1 -Action Start|Stop|Check`. Aplicação e testes nunca o ligam sozinhos.
     - Os testes de integração herdam `CasoPostgres` (`tests/apoio.py`) e usam o banco `aquagraph_test`, criado pelo bootstrap (item 5) e acessível pelo arquivo de senhas dos processos (item 4): pulam com motivo explícito quando o servidor está parado e **falham** com `AQUAGRAPH_EXIGIR_PG=1` (cap. 2 §2.6.7).
     - O fechamento de um marco que dependa do banco exige que esses testes **rodem**, não que sejam pulados.
  4. **Segredos e acessos.** As credenciais ficam só em `%LOCALAPPDATA%` (pgpass/DPAPI). Nada disso vai para o Git.
     - O `pgpass.conf` criado pelo setup tem a senha do superusuário (`*:aquagraph_admin`) e a do `aquagraph_dev` **só para o banco `aquagraph_dev`** (linha 96 do `setup_postgres_dev.ps1`; na revisão crítica, `aquagraph_dev` não conectou em `aquagraph_test` nem em `postgres` por ele: "no password supplied"). Fica restrito às ferramentas de administração do banco (`tools/db_bootstrap.py` e `tools\postgres_dev.ps1`, inclusive `-AsAdmin`); nenhum processo da aplicação (Web App, worker, agendador, filho do executor) nem os testes o recebem.
     - Nova ação `tools\postgres_dev.ps1 -Action PrepararAcessos [-Banco <nome>]` (TOP-05), idempotente e no estilo do setup (que recusa nova execução): lê as senhas de `credentials.dpapi.json` por DPAPI sem imprimi-las; como `aquagraph_admin`, cria o papel LOGIN `aquagraph_app_login` (membro de `aquagraph_app`, sem outro privilégio) com senha aleatória guardada no mesmo arquivo DPAPI; e grava `pgpass-processos.conf`, com a mesma ACL privada, contendo `aquagraph_dev` e `aquagraph_app_login` para os bancos `aquagraph_dev` e `aquagraph_test` e **nenhuma** linha de `aquagraph_admin`. A TOP-12 acrescenta `aquagraph_restore_test` com `-Banco`. Tudo registrado em `implement/tools/POSTGRES-DEV.md`.
     - `PGPASSFILE` dos processos (`implement/.env.example`, lançador `aquagraph_dev.ps1`, testes) aponta para `pgpass-processos.conf`. Conexão sem senha no código, configurável pelas variáveis `AQUAGRAPH_DB_*` (cap. 2 §2.7.2); padrão `127.0.0.1:55432`, banco `aquagraph_dev`.
  5. **Papéis.** `aquagraph_app`, `aquagraph_worker` e `aquagraph_prep` são papéis **NOLOGIN**, criados por `tools/db_bootstrap.py` (como `aquagraph_admin`, só local), em fases com autocommit (cap. 2 §2.6.6):
     - (a) conectado ao banco `postgres`, papéis e `GRANT … TO aquagraph_dev WITH SET TRUE` em blocos `DO … IF NOT EXISTS` (`implement/migrations/bootstrap/00_papeis.sql`);
     - (b) `CREATE DATABASE aquagraph_test OWNER aquagraph_dev`, emitido fora de transação depois de consultar `pg_database` em Python, porque `CREATE DATABASE` não roda dentro de bloco `DO`, função ou transação (verificado na revisão crítica, no PostgreSQL 17.11 local);
     - (c) o schema `aquagraph` fica a cargo do `env.py` do Alembic (`CREATE SCHEMA IF NOT EXISTS`).

     Na VPS, um `.sql` separado (`bootstrap/vps_01_banco.sql`, com `SELECT 'CREATE DATABASE …' WHERE NOT EXISTS (…)\gexec`) roda pelo `psql`. **Conexões:** o Web App entra como `aquagraph_app_login` também em desenvolvimento, espelhando a VPS; como não pode fazer `RESET ROLE` para o dono, a camada de privilégios vale como fronteira para ele. Worker, agendador, ferramentas e testes entram como `aquagraph_dev` e fazem `SET ROLE` para o papel do processo; para eles, o `SET ROLE` só valida os GRANTs (cap. 2 §2.6.4). Na VPS, logins separados para todos. Privilégios na DEC-040.
  6. **Orçamento de conexões.** A instância aceita `max_connections = 20`, com 3 reservadas ao superusuário: sobram 17. Pool do SQLAlchemy com `pool_pre_ping=True` e `pool_recycle=1800` em todo engine: `pool_size=2`/`max_overflow=2` no Web App e no worker; `1`/`1` no filho do executor e no agendador (que mantém ainda uma conexão dedicada ao lock consultivo); `NullPool` em ferramentas e testes, com `engine.dispose()` ao fim de cada classe de teste. Os tamanhos são configuráveis (`AQUAGRAPH_DB_POOL_TAMANHO`, `AQUAGRAPH_DB_POOL_EXTRA`) e o orçamento (app 4, worker 4, filho 2, agendador 2, ferramentas e testes até 5) fica em `POSTGRES-DEV.md`.
- **Alternativas consideradas:**
  - Docker: ausente nesta máquina.
  - SQLite: descartado pelo plano da F01 e pelo contrato do replay.
  - Só memória: não resolve a PND-017.
- **Consequências:** a PND-017 pode ser implementada e verificada localmente. Isso **não** é implantação operacional; o limite da DEC-018 continua valendo.
- **Artefatos afetados:**
  - `implement/data/environment/postgres-dev-validation-lucas.json` (novo);
  - `implement/tools/verify_postgres_dev.ps1` (proteção contra sobrescrita);
  - `implement/tools/postgres_dev.ps1` (ação `PrepararAcessos`; TOP-05 e TOP-12);
  - bootstrap `implement/migrations/bootstrap/00_papeis.sql` + `vps_01_banco.sql` + `implement/tools/db_bootstrap.py` (TOP-05);
  - `implement/tools/POSTGRES-DEV.md` (seções "segunda máquina", "acessos dos processos" e "orçamento de conexões");
  - DEC-018 (nota, `docs/plano/01-decisoes.md` §1.4);
  - `PROJECT_STATE.md`.
- **Como reverter:** `postgres_dev.ps1 -Action Stop` e remover `%LOCALAPPDATA%\AquaGraph\PostgreSQL-17.11-5`, que fica fora do Git. Os testes em memória continuam funcionando.

### DEC-027: Dependências mínimas e pins

- **Chave:** `dependencias`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 20), adotada pela decisão 1 do usuário (DEC-019).
- **Responsável:** proposta do executor (agente de implementação no Papel 1), por autorização do colaborador.
- **Data:** 2026-11-02.
- **Ratificação:** Helcio Nogueira (PO).
- **Contexto:** C-27 e C-26.
  - AGENTS.md §5 manda verificar a stack e a biblioteca padrão, justificar e fixar versões em `requirements.txt`, arquivo que não existe.
  - DEC-002 proíbe dependência nova sem justificativa escrita.
  - DEC-005 cita Folium/Pydeck/Plotly só como exemplo.
  - DEC-008 e a PND-011 citam o scikit-learn.
  - A DEC-013 (Aceita) cita só o APScheduler 3.x. SQLAlchemy + psycopg e Alembic aparecem só em `docs/implantacao.md` §3 (`:57-58`, `:223`), um documento de planejamento que diz que "as versões exatas ainda dependem da verificação da stack" (verificação cruzada: afirmação "DEC-013 traz SQLAlchemy, psycopg, Alembic" refutada).
  - Problema P1: `import wntr` falha sem `six`.
  - PyPI e dry-run: `docs/plano/01-decisoes.md` §1.1.
- **Decisão — critério do mínimo necessário, dentro da stack aprovada.**
  - Só entra pacote quando a biblioteca padrão e a stack aprovada não bastam. A stack aprovada é a da DEC-002/DEC-003 mais o APScheduler 3.x da DEC-013 (Aceita). SQLAlchemy, psycopg e Alembic vêm do planejamento de `docs/implantacao.md` §3 e da resolução recomendada do C-27 ("psycopg/SQLAlchemy/Alembic/APScheduler na fatia PostgreSQL; scikit-learn condicionado a PND-011"); por isso esta DEC é **provisória** e não invoca precedência de DEC Aceita.
  - Cada pacote entra no marco em que é usado, em commit próprio que atualiza `requirements.txt`, o lock e esta DEC.

| Pacote (pin) | Tipo | Justificativa (por que stdlib/stack não bastam) | Entra |
|---|---|---|---|
| `wntr==1.5.0`, `numpy==2.5.4`, `pandas==3.1.0`, `scipy==1.18.1`, `networkx==3.7`, `matplotlib==3.11.2` | stack aprovada | DEC-002/DEC-003 (já aprovados) | 1º commit de ambiente |
| `six==1.17.0` | direta (correção) | O WNTR 1.5.0 importa `six` em 6 módulos sem declará-lo. O python-dateutil 4.0.0 (2026-11-01) deixou de trazê-lo, e `import wntr` falha com `ModuleNotFoundError`. É a última versão. | 1º commit de ambiente |
| `python-dateutil==4.0.0` | transitiva fixada | Dependência do pandas (`>=2.9.0`) e do matplotlib; o código não a usa (`datetime`/`zoneinfo` bastam). Fica fixada porque foi a mudança na 4.0.0 que quebrou o ambiente, e esta é a versão com que a suíte passou. | 1º commit de ambiente |
| `streamlit==1.66.1` | direta | DEC-005; última versão. Exige `pandas<4` (compatível); smoke test e `AppTest` OK. O `streamlit.testing.v1.AppTest` dispensa pacote extra para testar a UI. | 1º commit de ambiente |
| `pydeck==0.9.3` | direta (já transitiva) | Mapa esquemático em `OrthographicView` sem mapa-base (DEC-029). Nenhum download novo. | 1º commit de UI |
| `altair==6.3.0` | direta (já transitiva) | Gráficos de série e comparação (`st.altair_chart`). Nenhum download novo. | 1º commit de UI |
| `psycopg[binary]==3.3.6` (psycopg 3.3.6 + psycopg-binary 3.3.6) | direta | **Driver PostgreSQL**: a stdlib não tem driver. A variante binária embute a libpq (sem compilador nem libpq local no Windows). Há wheel `cp312-win_amd64`, e os transitivos (`tzdata`, `typing_extensions`) já estão no venv. | M1 (TOP-04) |
| `SQLAlchemy==2.1.6` (só **Core**, sem ORM) | direta | `implantacao.md` §3 e resolução recomendada do C-27. Pool, evento `connect` para o `SET ROLE`, `sa.Table` espelhando as migrações e `INSERT … ON CONFLICT`/`FOR UPDATE SKIP LOCKED` compilados (verificado no `exp04`); SQL explícito para views, papéis e gatilhos (cap. 2 §2.6). Transitivo `typing_extensions` já presente. | M1 (TOP-04) |
| `alembic==1.20.1` (+ `Mako==1.4.3`, `MarkupSafe==3.0.4`) | direta | `implantacao.md` §3 e resolução recomendada do C-27. Revisões escritas à mão com `op.execute`, sem `autogenerate`; `--sql` gera DDL revisável (verificado no `exp04`). | M1 (TOP-05) |
| `APScheduler==3.11.3` (+ `tzlocal==5.4.5`; `tzdata` já presente) | direta | DEC-013 ("APScheduler 3.x, uma instância"). `BlockingScheduler` com as rotinas definidas no código, `max_instances=1` e `coalesce=True`. A persistência das rotinas não é necessária: os efeitos são tarefas idempotentes no banco (`chave_idempotencia`), e a instância única vem de `pg_try_advisory_lock` (cap. 2 §2.5.6). | M2 (TOP-06) |
| `scikit-learn==1.9.1` (+ `joblib==1.6.0`, `threadpoolctl==3.7.0`, `cloudpickle==3.1.2`, transitivos; `narwhals` 2.28.0 já presente) | direta, **condicionada à PND-011** | `RandomForestClassifier` da F07 (DEC-008/DEC-047) e candidato RF da F10 (DEC-049); o scipy não tem Random Forest. Há wheel `cp312-win_amd64`; requer `numpy>=1.24.1` e `scipy>=1.10.0`, compatíveis com os pins. Só é instalado na T07-09 **depois** de a PND-011 registrar "dependência scikit-learn decidida provisoriamente (DEC-027/DEC-047)" (`docs/plano/01-decisoes.md` §1.6); sem esse registro, vale a CT-03 (`scipy.stats`). O `joblib` entra só como transitivo: nenhum modelo é serializado com ele (DEC-047, item 12). | M7 (T07-09) |
| `websockets==17.4` | direta (já transitiva do Streamlit: `websockets<18,>=12.0.0`) | Só a ferramenta de evidência `tools/capturar_telas.py` (CDP; cap. 4 §4.10.4). Nenhum módulo de `src/` a importa; nenhum download novo. | M2 (TUI-08) |

  1. **Migrações:** Alembic com revisões escritas à mão.
     - Arquivos `implement/migrations/versions/NNNN_<nome>.py`, com SQL explícito via `op.execute` (tabelas, views, gatilhos e grants); sem `autogenerate`.
     - `implement/migrations/env.py` cria o schema **antes** da tabela de versão (no modo offline, o Alembic a criava antes; `exp04`) e aceita `-x schema=<nome>` para os schemas temporários de teste.
     - Papéis e banco de teste ficam no bootstrap em fases de `tools/db_bootstrap.py` (`bootstrap/00_papeis.sql` + `CREATE DATABASE` fora de transação), executado como superusuário local (DEC-026, item 5); o schema fica com o `env.py`.
     - Uma revisão aplicada nunca é editada: correção é revisão nova (cap. 2 §2.6.6).
  2. **Acesso ao banco:** SQLAlchemy 2.1 **Core** sobre psycopg 3, em repositórios (DEC-040); nenhum ORM. O `exp05` validou views, `FOR UPDATE`, inserção idempotente e papéis no PostgreSQL desta máquina.
  3. **Agendador:** APScheduler 3.11.3 em `src/tasks/scheduler.py` (`python -m src.tasks.scheduler`).
     - Instância única **por schema** por `pg_try_advisory_lock(<chave derivada do schema>)`; um segundo agendador do mesmo schema sai com código 2 (o schema `aquagraph_capturas` da ferramenta de capturas tem o seu).
     - Só registra tarefas idempotentes (`INSERT … ON CONFLICT DO NOTHING` por `chave_idempotencia`), inclusive a `liberacao_replay` devida a cada 1 s (DEC-041).
     - Janelas devidas calculadas a partir do banco: depois de um reinício, só as que faltam são registradas.
     - Não depende de navegador (CA-039). O desenho funcional é o da DEC-013 (agendador registra, worker executa) e de `implantacao.md` §3.
  4. **Testes:** `unittest` (stdlib) continua sendo o executor. O pytest 9.2.0 instalado no venv é opcional, não entra em `requirements.txt` e nenhum teste importa `pytest`.
  5. **Biblioteca padrão no lugar de pacotes:** `tomllib` (regras), `urllib.request` (HTTP do Ollama na F09; sem `requests` nem cliente `ollama`), `zoneinfo` (fusos; `tzdata` fixado via lock), `hashlib`/`json`/`csv`, `threading`/`signal` (worker e agendador), `logging`.
  6. **Excluídos explicitamente:** o ORM do SQLAlchemy (só Core), Celery, Redis, FastAPI, SHAP, lifelines, folium, plotly, streamlit-folium, `requests` como dependência direta e o cliente Python `ollama`.
  7. **Arquivos:**
     - `implement/requirements.txt`: só as diretas, com pins exatos e comentário apontando para esta DEC.
     - `implement/requirements-lock.txt`: `pip freeze` completo de um **venv limpo** instalado só a partir do `requirements.txt` (exclui pytest e dependências dele). Gerado por `implement/tools/gerar_lock.py` (biblioteca padrão): cria o venv descartável com `venv`, instala o `requirements.txt`, captura o `pip freeze` por `subprocess` e grava **UTF-8 sem BOM, com LF**. Não se usa o redirecionamento `>` do PowerShell 5.1: verificado nesta máquina, ele grava UTF-16LE com BOM (`FF FE`) num PowerShell sem perfil e UTF-8 com BOM (`EF BB BF`) no PowerShell do agente; o Git trataria o primeiro como binário e uma leitura `encoding="utf-8"` quebraria no segundo.

```powershell
# a partir de implement/
C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe -B tools\gerar_lock.py --saida requirements-lock.txt
```

     `implement/.gitattributes` recebe `requirements*.txt text eol=lf`, e o `test_verificar_ambiente.py` rejeita BOM e bytes NUL nos dois arquivos. Verificação, no venv de trabalho:

```powershell
C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe -m pip install -r implement\requirements-lock.txt
C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe -m pip check
C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe -B implement\tools\verificar_ambiente.py
```

- **Alternativas consideradas:**
  - Só psycopg, com executor de migrações próprio (`schema_migrations`) e agendador em laço com stdlib (versão inicial desta DEC): 6 distribuições a menos, mas diverge do APScheduler da DEC-013 (Aceita), do planejamento de `implantacao.md` §3 e da resolução recomendada do C-27, e exige cerca de 250 linhas de código próprio. Fica como caminho de reversão.
  - `python-dateutil==2.9.0.post0`: traria o `six`, mas não é a versão testada.
  - Só `requirements.txt`, sem lock: deixa os transitivos flutuarem, que é a causa do incidente do `six`.
- **Consequências:**
  - +8 distribuições para banco e agendador (psycopg, psycopg-binary, SQLAlchemy, alembic, Mako, MarkupSafe, APScheduler, tzlocal), +4 para a F07 e `websockets` declarado (já instalado).
  - A nota da `docs/plano/01-decisoes.md` §1.4 na DEC-013 registra só o pin do APScheduler e remete o resto a esta DEC.
- **Artefatos afetados:** `implement/requirements.txt`, `implement/requirements-lock.txt`, `implement/.gitattributes`, `implement/tools/gerar_lock.py`, `implement/tools/verificar_ambiente.py`, `implement/alembic.ini`, `implement/migrations/**`, `src/persistence/postgres/**`, `src/tasks/scheduler.py`, AGENTS.md §4-A ("Stack Verificada": subtabela "Planejadas (DEC-027, provisória)"; cada pacote passa a "Verificada" no commit que o instala e testa — DEC-022), DEC-002, DEC-005 e DEC-013 (notas, `docs/plano/01-decisoes.md` §1.4).
- **Como reverter, por item:**
  - Alembic: executor SQL próprio que aplique, em ordem, o SQL das revisões (tabela `schema_migrations`).
  - APScheduler: laço próprio chamando a mesma `registrar_rotinas_devidas(agora)`, com o mesmo lock consultivo.
  - SQLAlchemy: repositórios com psycopg direto (o SQL de views e gatilhos já é explícito).
  - Qualquer pacote: remover do `requirements.txt` e gerar o lock de novo.

### DEC-040: PostgreSQL como fonte canônica do estado operacional

- **Chave:** `persistencia-postgres`
- **Status:** Provisória — aguarda ratificação do PO, adotada pela decisão 1 do usuário (DEC-019). C-18 não pede decisão de produto, porque a DEC-013 e a DEC-018 já decidem; a ratificação é formal.
- **Responsável:** proposta do executor (agente de implementação no Papel 1), por autorização do colaborador.
- **Data:** 2026-11-02.
- **Ratificação:** Helcio Nogueira (PO).
- **Contexto:** C-18.
  - A DEC-006 (JSON/`DataStore`) não tem nota de substituição, embora a DEC-013 diga que a altera.
  - RNF-004 fala em "processo local".
  - `arquitetura.md` (Princípio 2 e §7) e SDD §4 ("subprocesso controlado") estão defasados.
  - O `DataStore` não atualiza nem persiste.
- **Decisão:**
  1. **O que vai para o PostgreSQL** (fonte canônica do estado operacional):
     - replay: preparações, amostras, resultados, execuções, liberações e leituras derivadas;
     - `AnalyticalTask` e metadados de artefatos;
     - cenários, alterações e resultados de cenário;
     - ocorrências e transições, inspeções, intervenções e pareceres;
     - avaliações da F07, recomendações da F06 e detecções da F10;
     - lotes, quarentena e `id_mapping`.

     Tudo no schema `aquagraph` do banco `aquagraph_dev` local.
  2. **`DataStore` em memória** continua servindo para testes unitários e como área de validação na importação, sem persistência.
  3. **Acesso** por repositórios:
     - portas em `src/persistence/ports.py` (`Protocol`);
     - implementação `src/persistence/memory.py`, sobre o `DataStore`, para testes e AppTest;
     - implementação `src/persistence/postgres/` com SQLAlchemy Core + psycopg e SQL explícito para views, papéis e gatilhos;
     - migrações Alembic (DEC-027); entidades contratuais como versões append-only em JSONB (`entity_versions`; cap. 2 §2.6).
  4. **Papéis e privilégios:**
     - `aquagraph_dev`: dono, aplica migrações.
     - `aquagraph_worker`: DML nas tabelas operacionais; executa ticks e tarefas.
     - `aquagraph_prep`: importações (preparação Net3 e mocks).
     - `aquagraph_app`: `SELECT` só nas views operacionais; `INSERT` em tarefas e em versões de entidade **só dos tipos** `Cenario`, `Inspecao`, `Intervencao`, `Ocorrencia` e `ParecerTecnico`, imposto no banco por RLS em `entity_ids` e `entity_versions` (`FOR INSERT TO aquagraph_app WITH CHECK (tipo IN (…))`); assim nem a Tela 2 nem o assistente F09, que rodam no mesmo processo, conseguem gravar versão de `Trecho`, `No`, `Bomba`, `Sensor` ou `Leitura` (AGENTS.md §3.5); nenhum `UPDATE` (mudança de status = nova versão append-only); nenhum acesso às tabelas `hydraulic_*`. Matriz completa no cap. 2 §2.6.4.
     - Tabelas append-only (laudos, transições, pareceres, liberações) não recebem `UPDATE`/`DELETE` de nenhum papel de aplicação.
  5. **WNTR fora do Web App.** O WNTR roda num **processo filho reutilizável** do worker (`SubprocessExecutor`), com limite de tempo e reinício após timeout ou queda (`EpanetSimulator` em diretório temporário por execução); o Web App nunca importa `wntr` (cap. 2 §2.0, A6).
  6. **Artefatos grandes** (ex.: relatórios e métricas da F07 e da F10) ficam em `%LOCALAPPDATA%\AquaGraph\dados\artefatos\` (`AQUAGRAPH_DIR_DADOS`), fora do Git, em JSON/CSV, com hash e metadados em `AnalysisArtifact`. Nenhum modelo é serializado com `pickle`/`joblib` (DEC-047, item 12).
  7. **Notas e correções de documentos:**
     - DEC-006: nota "Substituída quanto à persistência operacional pela DEC-013, DEC-018 e DEC-040; `DataStore` mantido para testes" (`docs/plano/01-decisoes.md` §1.4).
     - RNF-004: "monólito modular numa só base de código; processos Web App, worker e agendador separados; sem microsserviços".
     - Correções em `arquitetura.md` (Princípio 2, §7: Camada 3 no MVP = PostgreSQL) e em SDD §4.
- **Alternativas consideradas:**
  - SQLite: o contrato do replay exige PostgreSQL, e o SQLite não tem papéis nem views com privilégio.
  - Arquivos JSON: sem transações nem concorrência.
- **Consequências:** atende RNF-009/010 e dá base às tarefas do replay e das features.
- **Artefatos afetados:** `src/persistence/**`, `implement/migrations/versions/0001_*.py` em diante, DEC-006 (nota), `docs/requirements.md` (RNF-004), `docs/arquitetura.md`, `docs/architecture/SDD.md` §4.
- **Como reverter:** os repositórios abstraem o armazenamento, e a implementação em memória continua disponível.
