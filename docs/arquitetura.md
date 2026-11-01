# AquaGraph — Arquitetura de Software de Referência

| Campo | Valor |
|---|---|
| **Projeto** | AquaGraph |
| **Responsável** | Helcio Nogueira |
| **Metodologia** | SDD — Spec-Driven Development |
| **Status** | Arquitetura de Referência em 6 Camadas (Estável) |

---

## 1. Visão Geral e Princípios Arquiteturais

A arquitetura de referência do AquaGraph é estruturada em **seis camadas lógicas de responsabilidade**. Essa divisão organiza o desacoplamento de papéis e a rastreabilidade do dado, **não implicando obrigatoriamente microsserviços, múltiplos bancos de dados ou processos distribuídos**. 

No MVP (Etapa A), a solução permanece um **monólito modular Python 3.12 do ponto de vista lógico**. A implantação externa planejada (DEC-013) separa Web App, banco, agendador, worker e proxy em containers operacionais, sem transformar as camadas em microsserviços independentes.

### Princípios Norteadores:
1. **Problema e Valor antes da Tecnologia:** A arquitetura serve à investigação de anomalias, observabilidade da rede e prevenção de perdas, sem adoção injustificada de tecnologias complexas.
2. **Separação entre Arquitetura Lógica e Implantação Física:** As seis camadas definem contratos e limites de responsabilidade no código. Fisicamente, no MVP, executam no mesmo runtime local.
3. **Não-sobrescrita do Estado Observado:** Cenários hipotéticos e simulações são isolados e nunca poluem o cadastro nem as leituras reais.
4. **Independência dos Motores Analíticos:** A interface e os serviços de aplicação não dependem do LLM para seu funcionamento essencial. O assistente de IA é um componente de apoio cognitivo e explicação.
5. **EPANET em Duplo Papel:** Distinção entre (a) o modelo Net3 e resultados preparados/importados como referência e (b) o motor de cálculo executado via WNTR para preparar a reprodução ou testar cenários da Tela 2.
6. **Disponibilidade do Núcleo sem LLM:** Banco, motores, simulações, ingestão e interface convencional continuam operando com o notebook desligado; somente a interpretação agêntica dependente do Nemotron fica indisponível.

---

## 2. Diagrama Geral das Seis Camadas Lógicas

```mermaid
flowchart TD
    subgraph C1 ["Camada 1: Fontes de Dados Existentes (Read-Only)"]
        GIS_Src["GIS / SIG (Cadastro Geográfico)"]
        SCADA_Src["SCADA / Telemetria (Séries Temporais)"]
        Asset_Src["Cadastro de Ativos (ERP / Gestão)"]
        Maint_Src["Histórico de Manutenção (OS / Reparos)"]
        Sens_Src["Sensores de Campo (IoT / Pressão / Vazão)"]
        EPANET_Files["Arquivos EPANET (.INP / Resultados Legados)"]
    end

    subgraph C2 ["Camada 2: Núcleo de Integração AquaGraph"]
        AdpIn["Adaptadores de Entrada (Mocks no MVP)"]
        FlowIn["Fluxo: Receber → Validar → Normalizar → Vincular → Registrar → Disponibilizar"]
        IdMap["Mapeamento Explícito de IDs e Conflitos"]
        Audit["Proveniência, Rastreabilidade e Auditoria"]
    end

    subgraph C3 ["Camada 3: Modelo Digital Integrado da Rede"]
        subgraph G1 ["Topologia e Ativos"]
            Topo["Nós, Tubulações, Válvulas, Bombas, Reservatórios, Setores"]
        end
        subgraph G2 ["Estado Hidráulico"]
            HydState["Pressão nos Nós, Vazão e Velocidade nos Trechos<br/>(Origem, Disponibilidade, Validade, Atualidade)"]
        end
        subgraph G3 ["Histórico e Eventos"]
            HistEvents["Alertas, Manobras, Inspeções, Reparos, Rompimentos"]
        end
    end

    subgraph C4 ["Camada 4: Motores de Inteligência e Decisão"]
        EngDiag["A. Motor de Diagnóstico<br/>(Detecção e Localização de Anomalias)"]
        EngObs["B. Motor de Observabilidade<br/>(Planejamento de Sensores e Redução de Incerteza)"]
        EngRisk["C. Motor de Risco de Falhas<br/>(Priorização Preventiva de Ativos)"]
        EngSim["D. Motor de Simulação<br/>(Cenários Hidráulicos via WNTR / EPANET)"]
    end

    subgraph C5 ["Camada 5: Assistente de IA (LLM Local - Opcional)"]
        LLMAssist["Assistente Contextual de IA<br/>(Consulta, Explicação, Resumo de Trecho, Apoio a Cenários)"]
    end

    subgraph C6 ["Camada 6: Interface AquaGraph"]
        T1["Tela 1: Monitoramento Operacional<br/>(Replay temporal, mapa, alertas, diagnóstico)"]
        T2["Tela 2: Simulação e Testes<br/>(Cenários 'E Se', diferenças, sensores virtuais)"]
        ChatPanel["Painel Contextual do Assistente (Opcional)"]
    end

    %% Fluxos principais
    C1 -->|Arquivos / Mocks / Conectores| C2
    C2 -->|Entidades Validadas e Vinculadas| C3
    C3 <-->|Consultas de Estado e Topologia| C4
    C4 -->|Recomendações, Diferenças, Hipóteses| C6
    C3 -->|Topologia, Leituras, Histórico| C6
    
    %% Assistente de IA
    C3 -.->|Leitura de Contexto| C5
    C4 -.->|Leitura de Resultados| C5
    C5 -.->|Explicações e Resumos| ChatPanel

    %% Retorno de Campo (Feedback Loop)
    C6 -->|Registro de Laudos e Reparos (F08)| C2
```

---

## 3. Detalhamento das Camadas

### 3.1 Camada 1 — Fontes de Dados Existentes
Representa as fontes do modelo demonstrativo e, futuramente, sistemas legados
e instrumentos de operação. No MVP, a Net3 e os arquivos complementares são
fontes fixas; não há conexão de telemetria real.

| Fonte | Informações Fornecidas | Identificadores Típicos | Relação com a Rede | Tratamento no MVP |
|---|---|---|---|---|
| **Net3 / EPANET (.INP)** | Topologia, propriedades hidráulicas, padrões, controles e condições do modelo | IDs do arquivo adotado | Referência da rede demonstrativa e da preparação dos resultados | Artefato local versionado após inspeção |
| **GIS / SIG complementar** | Geometria geográfica e atributos ausentes do modelo | `ID_TRECHO`, `COD_GIS`, `ID_NO` | Enriquecimento cadastral, sem alterar o `.inp` | Mock GeoJSON identificado |
| **SCADA / Telemetria simulada** | Amostras de pressão, vazão, níveis e alarmes disponibilizadas no replay | `TAG_SCADA`, `ID_SENSOR`, `COD_ESTACAO` | Dados operacionais já liberados à Tela 1 | Resultados Net3/WNTR persistidos e consultas agendadas |
| **Cadastro de Ativos** | Dados contábeis, data de tombamento, fabricante, profundidade de assentamento, classe de pressão | `NUM_PATRIMONIO`, `ID_ERP` | Metadados atribuídos a tubulações, válvulas e conjuntos moto-bomba | Mock embutido nas propriedades cadastrais |
| **Histórico de Manutenção** | Ordens de serviço de vazamento, reparos, desobstruções, substituição de ramais | `NUM_OS`, `COD_CHAMADO`, `ID_ORDEM` | Associado a logradouros, trechos ou setores | Mocks em JSON (`intervencoes.json`, `inspecoes.json`) |
| **Sensores IoT** | Medidores de pressão em cavaletes (datallogers), sensores acústicos, ultrassônicos | `DEV_EUI`, `SERIAL_NUM` | Localização pontual por coordenadas ou nó da rede | Mock integrado em `sensores.json` |

> [!IMPORTANT]
> **Duplo Papel do EPANET:**
> 1. *Preparação:* o arquivo `.inp` adotado é carregado, inspecionado e usado para gerar resultados hidráulicos versionados.
> 2. *Execução analítica:* o motor EPANET via WNTR prepara a base fixa e executa cenários sob solicitação; nenhuma consulta da Tela 1 envia comandos físicos.

### 3.1.1 Modelo, resultados e mock data

- **Dados do modelo Net3:** somente informações efetivamente presentes no
  `.inp`, como topologia, propriedades hidráulicas, padrões e controles.
- **Resultados hidráulicos simulados:** pressão e demanda nos nós; vazão,
  velocidade e perda de carga nos trechos; níveis, estados e demais variáveis
  retornadas pelo EPANET/WNTR, sempre associadas ao instante da amostra.
- **Mock data complementar:** material, data de instalação, idade, profundidade,
  histórico de vazamentos, rompimentos, manutenção, sensores acústicos e
  ocorrências ausentes do modelo. Esses atributos são sintéticos e não alteram
  automaticamente rugosidade ou comportamento hidráulico.

Pressão permanece associada aos nós; vazão, velocidade e perda de carga aos
trechos. Conversões de unidade só podem ser feitas após inspeção das unidades
do arquivo e da saída do WNTR, com registro da conversão.

### 3.1.2 Duas telas e três fluxos

| Tela | Comportamento |
|---|---|
| **Tela 1 — Monitoramento Operacional** | Consulta a base de resultados pré-calculados e libera amostras conforme o relógio de demonstração. Não recalcula a hidráulica nem acessa amostras futuras. |
| **Tela 2 — Simulação e Testes** | Cria snapshot identificado, altera condições suportadas e executa cenário sob solicitação. Não aplica o resultado à Tela 1. |

```mermaid
flowchart LR
    N["Net3 .inp"] --> P["Importar, inspecionar e preparar EPS"]
    P --> R[("Base fixa de referência")]
    R --> T["Relógio + consultas agendadas"]
    T --> M["Tela 1: monitoramento simulado"]
    R --> S["Snapshot identificado"]
    S --> X["Tela 2: cenário alterado"]
    X --> W["WNTR sob solicitação"]
    W --> O["Resultado isolado"]
```

---

### 3.2 Camada 2 — Núcleo de Integração AquaGraph
Centraliza o pipeline determinístico de ingestão, garantindo que nenhum dado ruidoso ou conflitante polua o modelo digital.

#### Fluxo de Ingestão:
$$\text{Receber} \longrightarrow \text{Validar} \longrightarrow \text{Normalizar} \longrightarrow \text{Vincular} \longrightarrow \text{Registrar} \longrightarrow \text{Disponibilizar}$$

1. **Receber:** Adaptadores de entrada realizam a leitura de arquivos ou respostas de conectores.
2. **Validar:** Verificação de tipos, campos obrigatórios e limites físicos razoáveis (ex.: pressão $\in [0, 150]$ mca).
3. **Normalizar:** Padronização dimensional (pressão em `mca`, vazão em `L/s`, extensões em `m`, datas em ISO 8601 UTC/local com offset).
4. **Vincular:** Consulta à tabela de correspondência explícita (`id_mapping.json`). Registros sem vínculo conhecido são sinalizados como `"sem_vinculo"` e preservados; **nunca descartados ou associados arbitrariamente por proximidade**.
5. **Registrar:** Gravação com rastreabilidade da proveniência (`fonte`, `importado_em`, versão do adaptador) e geração de logs de auditoria e conflitos.
6. **Disponibilizar:** Publicação das entidades no modelo digital integrado (`DataStore`).

---

### 3.3 Camada 3 — Modelo Digital Integrado da Rede
Representação semântica consistente e temporalmente versionada da rede física, dividida em três agrupamentos estruturais:

1. **Topologia e Ativos:**
   - Elementos: Nós (junções, reservatórios, tanques), Trechos (tubulações), Válvulas (VRPs, bloqueio), Bombas e Setores delimitados.
   - Preserva conectividade, geometria, atributos cadastrais e qualidade do cadastro (`completo`, `parcial`, `estimado`, `desconhecido`).
2. **Estado Hidráulico:**
   - Grandezas físicas: Pressão pontual (nos nós), vazão e velocidade de escoamento (nos trechos).
   - Classificação ortogonal obrigatória em 4 dimensões: **Origem** (`medida`, `estimada`, `simulada`, `ilustrativa`), **Disponibilidade** (`disponivel`, `indisponivel`, `pendente`), **Validade** (`valida`, `invalida`, `suspeita`, `nao_verificada`) e **Atualidade** (`atual`, `desatualizada`).
   - Identificação do instante de referência temporal.
3. **Histórico e Eventos:**
   - Log contínuo de alterações operacionais (manobras de válvulas, partidas de bombas), alarmes telemétricos, ocorrências registradas, ordens de inspeção e intervenções/reparos concluídos.

> [!NOTE]
> O Modelo Digital **não é uma réplica perfeita da rede real**. Ele reflete o melhor conhecimento disponível e documenta explicitamente suas incertezas e lacunas.

---

### 3.4 Camada 4 — Motores de Inteligência e Decisão

Os motores representam módulos analíticos especializados que consomem os contratos do Modelo Digital:

```mermaid
flowchart LR
    MD["Camada 3: Modelo Digital"] --> MD_Diag["A. Diagnóstico"]
    MD --> MD_Obs["B. Observabilidade"]
    MD --> MD_Risk["C. Risco de Falhas"]
    MD --> MD_Sim["D. Simulação"]
    
    MD_Obs -.->|Solicita Cenários Perturbados| MD_Sim
    MD_Diag -.->|Compara com Referência| MD_Sim
```

#### Módulo A: Diagnóstico (Detecção e Localização)
- **Responsabilidade:** Identificar discrepâncias entre o comportamento observado e a referência operacional, sugerindo trechos candidatos sob suspeita.
- **Entradas:** Leituras telemétricas recentes, séries históricas de referência (linha de base), topologia do setor e eventos operacionais registrados.
- **Saídas:** Lista de ocorrências, evidências estruturadas, hipóteses concorrentes e trechos candidatos.
- **Limites e Regras:** Anomalia $\neq$ vazamento confirmado. Não fornece localização pontual exata. Se os dados forem insuficientes para discriminar hipóteses, aponta-as expressamente como **indistinguíveis** (**CA-007**).
- **MVP vs Futuro:** No MVP, consome ocorrências com evidências mock estruturadas e regras de gradiente simples; futuramente integrará algoritmos de balanço hídrico de DMA e inteligência baseada em modelos.
- **Separação F10:** Detecção de possível vazamento atual, localização de candidatos e prognóstico F07 são capacidades distintas, com entradas, rótulos, horizontes e métricas próprios. Um score de detecção/localização não é probabilidade calibrada sem avaliação específica.

#### Módulo B: Observabilidade (Planejamento de Sensores)
- **Responsabilidade:** Avaliar a cobertura de observação da rede e quantificar o ganho de informação trazido por novos pontos de monitoramento (sensores virtuais).
- **Entradas:** Topologia da rede, sensores existentes, cenários hipotéticos a diferenciar, ruído instrumental estimado e pontos viáveis de instalação.
- **Saídas:** Mapeamento de zonas cegas, pontos recomendados de medição e cálculo de ganho de discriminação.
- **Limites e Regras:** Cobertura espacial $\neq$ capacidade de distinguir hipóteses. Se o sensor virtual não melhorar a discriminação, emite parecer de **`sem_ganho = true`** (**CA-008**). Não simula acústica nativa no EPANET.
- **MVP vs Futuro:** No MVP, avaliação baseada em deltas de pressão/vazão pré-calculados entre cenários alternativos nos mocks; futuramente integrará matrizes de sensibilidade hidráulica calculadas no WNTR.

#### Módulo C: Risco de Falhas (Priorização Preventiva de Manutenção)
- **Responsabilidade:** Organizar a carteira de tubulações para inspeção preventiva antes da ocorrência de rompimentos catastróficos.
- **Entradas:** Histórico de rompimentos do ativo e da vizinhança, material, idade/ano de assentamento, regime de pressão operacional e consequência estimada da falha (diâmetro nominal).
- **Saídas:** Lista ordenada de trechos (`AvaliacaoPrioridade`), fatores explicativos presentes e ausentes e índice de incerteza cadastral.
- **Limites e Regras:** Pontuação de prioridade $\neq$ probabilidade calibrada de falha. Ausência de histórico $\neq$ ausência de risco. Cadastro incompleto **não** reduz a prioridade (**CA-009**).
- **MVP vs Futuro:** No MVP, o motor preditivo de F07 é a abordagem aprovada pela **DEC-008**: Random Forest ou análise de sobrevivência, com horizonte de 12 meses, validação temporal estrita, explicabilidade por atributo e ajuste explícito de incerteza cadastral. Retreinamento automático e calibração contínua permanecem fora do MVP.

#### Módulo D: Simulação (Cenários Hidráulicos)
- **Responsabilidade:** Calcular o comportamento físico da rede sob condições de contorno alternativas (manobras, variações de demanda, vazamentos hipotéticos).
- **Entradas:** Topologia da versão ativa da rede, demandas base, curvas de modulação e modificações do cenário alternativo (`AlteracaoCenario`).
- **Saídas:** Perfis de pressão nos nós, vazões e velocidades nos trechos, e matriz de deltas ($\Delta P, \Delta Q$) em relação à referência.
- **Limites e Regras:** O cenário de referência original é estritamente imutável. Resultados ilustrativos devem ser visualmente diferenciados de simulações calculadas. Trata estados de pendência (**CA-006**) sem exibir zeros.
- **MVP vs Futuro:** No MVP, o `WNTRSimulationAdapter` prepara os resultados hidráulicos da Net3 antes do replay da Tela 1; a Tela 2 usa o mesmo contrato para cenários sob solicitação. Mock data complementar não substitui resultados hidráulicos.

---

### 3.5 Camada 5 — Assistente de IA com LLM Local
Componente de suporte à exploração cognitiva, projetado para operar com modelos de linguagem de execução local.

- **Finalidade:**
  - Consultar dados e resultados consolidados do Modelo Digital e dos Motores.
  - Explicar evidências de uma anomalia em linguagem acessível e resumir históricos de trechos.
  - Orientar a navegação do operador pela interface.
  - Apoiar a preparação e parametrização de novos cenários para revisão humana.
- **Diretriz de Execução Local:** Alinhado a requisitos de privacidade e soberania de dados operacionais de infraestruturas críticas. A infraestrutura aprovada (**DEC-010**) utiliza **Ollama local** (`http://localhost:11434`) com o modelo **Nemotron 3 Nano 4B** (~2,8–2,9 GB download), garantindo baixo consumo de memória ($\le 3.5$ GB) e autonomia offline.
- **Regras Arquiteturais Obrigatórias para o Assistente:**
  1. **Apoio estrito em fatos recuperados:** O assistente só responde com base em dados obtidos via contratos formais do Modelo Digital ou saídas da Camada 4.
  2. **Proibição de alucinações técnicas:** Não inventa pressões, diagnósticos, resultados de simulação ou probabilidades de falha.
  3. **Não realiza cálculo numérico:** Cálculos hidráulicos são monopólio do motor de simulação (WNTR), nunca do gerador de texto do LLM.
  4. **Sem autonomia operacional:** O assistente não altera cadastros, não finaliza ocorrências e não envia comandos a atuadores da rede.
  5. **Textos são dados:** Relatórios importados e notas de campo são tratados estritamente como dados, nunca como instruções prompt injection para o agente.
  6. **Resiliência e Desacoplamento:** A indisponibilidade total do LLM **não afeta nenhuma funcionalidade central do AquaGraph** (mapas, consultas, alertas, rankings de prioridade e simulações continuam operando normalmente).

---

### 3.6 Camada 6 — Interface AquaGraph
Ponto focal de interação com o profissional de saneamento, implementada como um **Web App em Python com Streamlit** (**DEC-005**), dividida em duas telas unificadas e conectadas:

#### Tela 1 — Monitoramento e Diagnóstico
- *Pergunta central:* "O que está acontecendo na rede e onde preciso prestar atenção?"
- *Componentes:* Seletor de Setor com sincronização global (**CA-001**), Mapa temático vetorial, Resumo de Alertas (sensores mudos **CA-004**, leituras desatualizadas **CA-003**), Painel de Detalhes do Trecho com histórico e cadastro incompleto preservado (**CA-002**), Investigação de Ocorrências com hipóteses concorrentes (**CA-007**) e Ação rápida "Investigar no Simulador".
- *Visualização de Prioridades:* A ordenação preventiva de manutenção (F07) é embutida contextualmente nesta tela, eliminando a criação de um terceiro módulo disperso no MVP.

#### Tela 2 — Simulação e Planejamento
- *Pergunta central:* "O que aconteceria se eu alterasse esta condição da rede?"
- *Modo 1 (Cenários Operacionais):* Criação de clones de referência, aplicação de alterações e visualização de mapas diferenciais de pressão/vazão.
- *Modo 2 (Planejamento de Sensores):* Posicionamento de sensor virtual sobre nós candidatos, avaliação de ganho discriminatório e alerta para sensores sem ganho (**CA-008**).

#### Painel Contextual do Assistente:
Pode ser aberto sob demanda nas duas telas, auxiliando o operador a interpretar gráficos complexos ou resumos históricos sem intermediar as consultas transacionais normais da interface.

---

## 4. Fluxo de Retorno de Campo (Feedback Loop / Aprende)

O fluxo de retorno fecha o ciclo operacional do produto:

```mermaid
sequenceDiagram
    autonumber
    actor Inspetor as Técnico de Campo / Operador
    participant UI as Camada 6: Interface (F08)
    participant Core as Camada 2: Núcleo de Integração
    participant MD as Camada 3: Modelo Digital
    participant Risk as Camada 4-C: Motor de Risco

    Inspetor->>UI: Registra Laudo de Inspeção / Intervenção
    UI->>Core: Envia registro (resultado, notas, fotos, novo material)
    Core->>Core: Valida dados e vincula IDs
    Core->>MD: Grava laudo em Histórico e Eventos
    alt Resultado Confirmado
        MD->>MD: Atualiza status da Ocorrência para "Confirmada" / "Resolvida"
        MD->>MD: Atualiza cadastro do trecho com novo reparo
    else Resultado Inconclusivo (CA-010)
        MD->>MD: Mantém Ocorrência como "Em Investigação"
        MD->>UI: Emite recomendação de método alternativo de inspeção
    end
    MD->>Risk: Notifica novo evento histórico para recálculo futuro de prioridades
```

- **Preservação de Evidências:** A hipótese diagnóstica original, as evidências que a motivaram e o laudo de campo são preservados em versões históricas imutáveis para permitir auditoria de acurácia retrospectiva.
- **Significado de "Aprender":** No MVP, consiste no registro sistemático e recuperação estruturada dos dados para reavaliação humana. Não contempla retreinamento autônomo de modelos nesta etapa.

---

## 5. Relação com o Fluxo Operacional

| Etapa | Papel na Arquitetura em 6 Camadas |
|---|---|
| **Detecta** | **Diagnóstico (4-A)** identifica anomalias a partir de leituras da **Camada 3** em relação à linha de base. |
| **Localiza** | **Diagnóstico (4-A)** cruza evidências e topologia para delimitar trechos candidatos sob suspeita. |
| **Investiga** | **Observabilidade (4-B)** e **Simulação (4-D)** avaliam hipóteses concorrentes e recomendam próximas medições. |
| **Prioriza** | **Serviços de Aplicação** organizam ocorrências (urgência de investigação) e tubulações (risco preventivo via **4-C**). |
| **Aprende** | **Núcleo de Integração (2)** e **Histórico (3)** registram laudos de campo e sustentam reavaliações estruturadas. |

*O Modelo Digital (3) sustenta todas as etapas. O Assistente de IA (5) atua transversalmente explicando decisões e facilitando o acesso à informação.*

---

## 6. Caminhos Fim a Fim (End-to-End Traces)

### 6.1 Da Importação de Telemetria até a Interface
1. Arquivo `mocks/scada/leituras.json` (Camada 1) é lido pelo `SCADAAdapter` (Camada 2).
2. O dado passa por normalização de unidades ($mca$) e validação temporal (verificando se timestamp $> 2h \implies$ desatualizada).
3. O identificador do sensor é vinculado ao nó correspondente via `id_mapping.json`.
4. A leitura é inserida no `DataStore` (Camada 3) com a quádrupla: `medida`, `disponivel`, `valida`, `desatualizada`.
5. O `NetworkQueryService` recupera as leituras do setor e alimenta o `SectorDashboard` e o `MapViewer` (Camada 6), exibindo o badge de leitura desatualizada (**CA-003**).

### 6.2 Da Detecção da Investigação até o Registro em Campo
1. Ocorrência `OCO-2026-001` é identificada com trechos candidatos `T-004` e `T-005` (Camada 4-A).
2. O operador consulta o painel na Tela 1 e clica em "Investigar no Simulador" (Camada 6).
3. A Tela 2 abre um clone de cenário e compara o vazamento com variação de consumo (Camada 4-D).
4. Ao constatar que os dados existentes deixam as hipóteses indistinguíveis (**CA-007**), o operador solicita inspeção de campo para o trecho `T-004`.
5. A equipe de campo realiza o teste acústico e reporta ruído excessivo de tráfego, classificando a inspeção como "inconclusiva".
6. O operador submete o laudo no `InspectionRecorder` (Camada 6 $\to$ Camada 2).
7. O `FieldResultService` registra o laudo, mantém a ocorrência no estado `"em_investigacao"` e sugere método alternativo de inspeção noturna (**CA-010**).

---

## 7. Mapeamento de Maturidade (Mock vs. Cálculo Real vs. Futuro)

| Componente | Etapa A (MVP Atual) | Etapa B (Integração WNTR) | Etapa C (Produção e Validação) |
|---|---|---|---|
| **Fontes Camada 1** | `.inp` Net3 versionado + mock data complementar identificado | Conectores de banco de dados e APIs corporativas | Integrações corporativas contínuas |
| **Integração Camada 2** | Preparação da Net3 e persistência/replay planejados | Ingestão contínua com histórico persistente | Governança operacional de múltiplas fontes |
| **Modelo Camada 3** | Modelo Net3 normalizado e referência temporal imutável | Banco relacional/geoespacial com dados operacionais | Modelo federado de concessionária |
| **Diagnóstico 4-A** | Regras aplicadas aos resultados liberados e evidências sintéticas identificadas | Regras com telemetria operacional | Modelos estatísticos validados |
| **Observabilidade 4-B** | Comparação de cenários Net3 sob solicitação | Análise de sensibilidade com dados operacionais | Otimização combinatória com custos reais |
| **Risco 4-C** | Fórmula ponderada transparente e ajuste de incerteza | Fórmula ponderada integrada ao histórico operacional | Modelos de aprendizado de máquina validados temporalmente |
| **Simulação 4-D** | Preparação Net3/WNTR e cenários isolados sob solicitação | Calibração com telemetria operacional | Simulação automatizada calibrada |
| **Assistente 5 (LLM)** | Especificado e planejado (arquitetura desacoplada) | Protótipo com LLM local para consultas básicas | Assistente integrado com orquestração de ferramentas |
| **Interface Camada 6** | Duas telas conectadas (Web Python) | Duas telas com mapas interativos e gráficos dinâmicos | Interface operacional de suporte a centro de controle |
