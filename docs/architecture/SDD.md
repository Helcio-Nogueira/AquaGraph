# AquaGraph — Software Design Document (SDD)

| Campo | Valor |
|---|---|
| **Projeto** | AquaGraph |
| **Product Owner** | Helcio Nogueira |
| **Metodologia** | SDD — Spec-Driven Development |
| **Status** | Especificação Arquitetural Consolidada |

---

## 1. Propósito e Contexto

- **Problema:** A baixa integração entre sistemas legados (GIS, SCADA, manutenção e modelos hidráulicos) dificulta a investigação ágil de anomalias, o planejamento de instrumentação e a priorização preventiva de tubulações em redes de água.
- **Usuários-Alvo:** Profissionais de saneamento (engenheiros de operação/manutenção, técnicos de telemetria e planejadores de concessionárias e autarquias — **DEC-012**).
- **Resultado Esperado:** Plataforma unificada de suporte à decisão operacional no ciclo **Detecta $\to$ Localiza $\to$ Investiga $\to$ Prioriza $\to$ Aprende**.
- **Documento Detalhado de Produto:** Consulte [`docs/produto.md`](../produto.md).

---

## 2. Escopo do MVP (Etapa A)

- **Em Escopo:**
  - Net3 completa como um único setor demonstrativo, sem particionamento interno.
  - 2 telas conectadas com responsabilidades distintas: *Monitoramento Operacional* e *Simulação e Testes*.
  - Reprodução temporal determinística de resultados previamente preparados para a Tela 1.
  - Execução sob solicitação de cenários alternativos na Tela 2, sem aplicação na operação reproduzida.
  - Comparação de cenários, detecção/localização experimental e posicionamento de sensores virtuais.
  - Priorização preventiva explicável por modelo preditivo de falhas (DEC-008), com horizonte de 12 meses, validação temporal e índice explícito de incerteza cadastral.
  - Registro de resultados de inspeções de campo (retroalimentando histórico).
- **Fora de Escopo:**
  - Envio de comandos acidentais ou controle operacional de rede física.
  - Retreinamento automático de Machine Learning no MVP; treinamento experimental controlado e versionado pode existir quando houver dados elegíveis.
  - Conexão operacional em tempo real com APIs proprietárias de terceiros.
  - Simulação física de ruído acústico de vazamentos no EPANET.

---

## 3. Requisitos e Rastreabilidade

- Registro formal com critérios verificáveis Dado/Quando/Então: [`docs/requirements.md`](../requirements.md).
- Especificações das funcionalidades F01–F10: [`docs/specs/`](../specs/README.md).
- Critérios Canônicos Verificáveis (CA-001 a CA-022 e critérios operacionais de implantação CA-037 a CA-054, numeração da DEC-023): [`docs/validacao.md`](../validacao.md).

---

## 4. Contexto do Sistema e Fronteiras de Confiança

| Ator ou Sistema Externo | Interação | Dados Trocados | Fronteira de Confiança |
|---|---|---|---|
| **Operador / Engenheiro** | Visualização e comandos analíticos | Telas 1 e 2, parâmetros de cenários e laudos | Canal autenticado / Aplicação local |
| **GIS / Cadastro** | Leitura cadastral e topológica | Nós, tubulações, materiais, cotas | Somente Leitura (Read-Only) |
| **SCADA / Telemetria** | Leitura de séries temporais | Pressões, vazões, status de comunicação | Somente Leitura (Read-Only) |
| **Sistema de Manutenção** | Histórico e laudos de campo | Ordens de serviço, intervenções | Leitura de histórico / Gravação de laudo |
| **Motor Hidráulico (WNTR)** | Simulação numérica | Modelos `.inp`, cenários e pressões | Subprocesso controlado local |
| **Assistente de IA Local** | Consulta de contexto e explicação | Consultas em linguagem natural e citações | Processo local desacoplado (Read-Only) |

---

## 5. Arquitetura de Referência em Seis Camadas

A arquitetura adota uma organização em **seis camadas lógicas de responsabilidade**. No código, o MVP permanece um monólito modular Python 3.12; na implantação externa planejada pela DEC-013, Web App, banco, agendador, worker e proxy são containers operacionais, não microsserviços de domínio independentes.

1. **Camada 1:** Fontes de Dados Existentes (GIS, SCADA, Manutenção, Ativos, EPANET legados).
2. **Camada 2:** Núcleo de Integração (Receber $\to$ Validar $\to$ Normalizar $\to$ Vincular $\to$ Registrar $\to$ Disponibilizar).
3. **Camada 3:** Modelo Digital Integrado (Topologia/Ativos, Estado Hidráulico, Histórico/Eventos), incluindo a separação entre referência completa e dados operacionais já liberados.
4. **Camada 4:** Motores de Inteligência e Decisão (Diagnóstico, Observabilidade, Risco de Falhas, Simulação WNTR).
5. **Camada 5:** Assistente de IA Contextual com LLM Local (Opcional / Desacoplado).
6. **Camada 6:** Interface AquaGraph (Tela 1: Monitoramento/Diagnóstico e Tela 2: Simulação/Planejamento).

Para o diagrama estrutural completo, matriz detalhada de responsabilidades e regras de fluxo, consulte [`docs/arquitetura.md`](../arquitetura.md).

### 5.1 Distinção operacional entre as telas

| Tela | Função no MVP | Fonte e mutabilidade |
|---|---|---|
| **Tela 1 — Monitoramento Operacional** | Exibir medições simuladas disponibilizadas automaticamente conforme o relógio de demonstração, alertas e análises aplicáveis à janela já liberada | Consulta resultados Net3/WNTR previamente persistidos; não recalcula a hidráulica a cada atualização e não acessa amostras futuras |
| **Tela 2 — Simulação e Testes** | Criar e executar cenários hipotéticos com alterações de demanda, bombas, válvulas, vazamentos e sensores conforme o contrato | Usa cópia ou snapshot identificado da referência; seus resultados não alteram a Tela 1, seu relógio, alertas ou histórico |

O MVP deve exibir na Tela 1 a indicação **“Modo demonstração — telemetria simulada”**,
o cenário, a reprodução, o instante simulado, a última atualização e o estado
da reprodução. A Tela 2 deve exibir ambiente de testes, cenário-base, alterações,
status e resultados comparativos.

### 5.2 Fluxos de preparação, reprodução e simulação

```mermaid
flowchart LR
    A["Net3 .inp + versão WNTR"] --> B["Inspecionar e registrar origem/hash"]
    B --> C["Executar preparação EPS"]
    C --> D["Resultados fixos versionados"]
    D --> E[("PostgreSQL: referência completa")]
    E --> F["Relógio + agendador"]
    F --> G[("PostgreSQL: amostras liberadas")]
    G --> H["Tela 1: monitoramento"]
    E --> I["Snapshot identificado"]
    I --> J["Tela 2: cenário alterado"]
    J --> K["WNTR sob solicitação"]
    K --> L["Resultado isolado"]
```

A preparação ocorre uma vez por configuração versionada; a reprodução apenas
libera amostras existentes. Os detectores e demais análises operacionais
consomem somente as amostras já liberadas e os sensores selecionados.

---

## 6. Modelo de Dados e Contratos

- 13 Entidades padronizadas com unidades normalizadas (mca, L/s, m, mm, ISO 8601).
- 4 Dimensões ortogonais obrigatórias para leituras: **Origem**, **Disponibilidade**, **Validade** e **Atualidade**.
- Contratos com esquemas e exemplos JSON: [`contracts/README.md`](../../contracts/README.md).
- Dicionário de entidades e mapeamento de IDs: [`docs/dados.md`](../dados.md).

---

## 7. Decisões e Pendências

- Registro de Decisões de Arquitetura (ADRs): [`docs/decisoes.md`](../decisoes.md).
- Registro de Pendências e Questões Abertas: [`docs/pendencias.md`](../pendencias.md).
- Roadmap das Etapas A, B e C: [`docs/roadmap.md`](../roadmap.md).
- Auditoria de estado e evidências: [`docs/auditoria.md`](../auditoria.md).
- Implantação, persistência e operação: [`docs/implantacao.md`](../implantacao.md).

## 8. Governança SDD e Fronteiras dos Agentes

A decisão PND-006 / DEC-008 não altera a separação de responsabilidades do SDD. A priorização preventiva é implementada como uma capacidade analítica distribuída entre papéis, com contratos e critérios de aceite aprovados pelo Papel 1:

| Papel do agente | Responsabilidade em F07 / DEC-008 | Limites explícitos |
|---|---|---|
| **1. Especificação e Produto** | Manter `docs/decisoes.md`, `docs/pendencias.md`, `docs/specs/F07-priorizacao-manutencao/**`, requisitos e critérios de aceite. | Não implementa treinamento, inferência, UI ou testes de produção. Aprova alterações de comportamento e contratos em coordenação com o Product Owner. |
| **2. Dados e Integração** | Fornecer os contratos e os dados de entrada do Modelo Digital: cadastro, material, ano de assentamento, diâmetro, extensão, pressão e histórico de falhas/intervenções, preservando proveniência e lacunas. | Não calcula risco, não treina modelos e não define apresentação. Dados mock não podem ser apresentados como base histórica real de treinamento. |
| **3. Interface** | Integrar o ranking à Tela 1, exibindo propensão, fatores explicativos, fatores ausentes, horizonte de 12 meses e incerteza cadastral. | Não implementa fórmulas, treinamento, inferência ou regras de risco. Apenas consome `AvaliacaoPrioridade` e contratos aprovados. |
| **4. Simulação e Análise** | Implementar `PredictiveFailureModel`, `PriorityCalculationService` e a explicabilidade do ranking conforme F07, incluindo Random Forest ou análise de sobrevivência quando houver dados elegíveis. | Não altera o estado observado, não acessa formatos proprietários diretamente e não declara calibração preditiva sem validação temporal. Não realiza retreinamento automático no MVP. |
| **5. Validação** | Verificar CA-009, divisão temporal sem *data leakage*, horizonte de 12 meses, explicabilidade, tratamento de dados ausentes e distinção entre resultado ilustrativo e modelo treinado. | Não substitui evidência operacional por demonstração visual nem inventa métricas de desempenho. |

### Contrato mínimo da priorização preditiva

O Papel 4 deve consumir exclusivamente contratos do Modelo Digital e produzir uma avaliação que contenha, no mínimo:

- propensão ou escore preditivo para falha no horizonte de 12 meses;
- identificação e versão do modelo/dataset utilizado;
- fatores que contribuíram para a avaliação e fatores ausentes;
- índice e classificação de incerteza cadastral;
- indicação explícita quando a saída for ilustrativa, não treinada ou não validada operacionalmente.

Até existir uma base histórica elegível e uma validação temporal auditável, mocks servem apenas para testar fluxo, contratos e interface. Eles não podem sustentar a alegação de modelo treinado, acurácia ou calibração em rede real.

## 9. Implantação física e processamento

As seis camadas continuam sendo limites lógicos. Conforme DEC-013, a implantação física planejada usa uma VPS externa para Web App, persistência, agendamento, workers, motores analíticos, simulação e artefatos; o notebook hospeda apenas Ollama/Nemotron, acessível por rede privada Tailscale. O núcleo não depende do LLM.

O agendador não executa trabalho pesado nem é iniciado por renderizações da interface. Ele grava tarefas no PostgreSQL; um worker as reivindica atomicamente, executa com limites e persiste status, resultados, versões, heartbeat e erros. Consulte [docs/implantacao.md](../implantacao.md).
