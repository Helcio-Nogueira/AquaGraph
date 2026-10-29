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
  - 1 setor principal (Setor Alpha) com investigação completa de ocorrência e lacunas deliberadas de cadastro.
  - 1 setor mínimo (Setor Beta) para validação de filtros e isolamento.
  - 2 telas conectadas: *Monitoramento e Diagnóstico* (com priorização preventiva integrada) e *Simulação e Planejamento*.
  - Comparação de cenários operacionais ilustrativos e posicionamento de sensores virtuais.
  - Priorização preventiva explicável com fórmula transparente de pesos configuráveis.
  - Registro de resultados de inspeções de campo (retroalimentando histórico).
- **Fora de Escopo:**
  - Envio de comandos acidentais ou controle operacional de rede física.
  - Retreinamento automático de Machine Learning no MVP.
  - Conexão em tempo real com APIs proprietárias de terceiros (usar mocks na Etapa A).
  - Simulação física de ruído acústico de vazamentos no EPANET.

---

## 3. Requisitos e Rastreabilidade

- Registro formal com critérios verificáveis Dado/Quando/Então: [`docs/requirements.md`](../requirements.md).
- Especificações das 9 Funcionalidades (F01 a F08 MVP + F09 Assistente IA): [`docs/specs/`](../specs/README.md).
- Critérios Canônicos Verificáveis (CA-001 a CA-013): [`docs/validacao.md`](../validacao.md).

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

A arquitetura adota uma organização em **seis camadas lógicas de responsabilidade**, implementada no MVP como um **monólito modular em processo único Python 3.12**, sem microsserviços e sem infraestrutura distribuída.

1. **Camada 1:** Fontes de Dados Existentes (GIS, SCADA, Manutenção, Ativos, EPANET legados).
2. **Camada 2:** Núcleo de Integração (Receber $\to$ Validar $\to$ Normalizar $\to$ Vincular $\to$ Registrar $\to$ Disponibilizar).
3. **Camada 3:** Modelo Digital Integrado (Topologia/Ativos, Estado Hidráulico, Histórico/Eventos).
4. **Camada 4:** Motores de Inteligência e Decisão (Diagnóstico, Observabilidade, Risco de Falhas, Simulação WNTR).
5. **Camada 5:** Assistente de IA Contextual com LLM Local (Opcional / Desacoplado).
6. **Camada 6:** Interface AquaGraph (Tela 1: Monitoramento/Diagnóstico e Tela 2: Simulação/Planejamento).

Para o diagrama estrutural completo, matriz detalhada de responsabilidades e regras de fluxo, consulte [`docs/arquitetura.md`](../arquitetura.md).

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
