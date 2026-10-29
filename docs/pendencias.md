# AquaGraph — Registro de Pendências e Questões Abertas

| Campo | Valor |
|---|---|
| **Projeto** | AquaGraph |
| **Responsável** | Helcio Nogueira |
| **Metodologia** | SDD — Spec-Driven Development |
| **Status** | Ativo |

---

## 1. Visão Geral das Pendências

Este registro mapeia formalmente todas as incertezas, decisões dependentes de aprovação humana e validações operacionais que impactam o rumo do projeto. As pendências são geridas de modo a **não bloquear** o avanço das tarefas independentes de especificação e desenvolvimento de protótipo com mocks.

---

## 2. Tabela Consolidada de Pendências

| ID | Questão | Impacto | Responsável | Condição para Resolução | Status |
|---|---|---|---|---|---|
| **PND-001** | Definição final de comprador, usuário-alvo e modelo de acesso aos dados | **Alto:** orienta tom de voz da UI, relatórios executivos e requisitos de segurança | Helcio Nogueira | Entrevistas com operadores e decisão estratégica de mercado | **RESOLVIDA (Foco estrito em concessionárias e autarquias de saneamento — DEC-012)** |
| **PND-002** | Escolha da tecnologia de frontend (Web Python vs SPA React vs Desktop) | **Alto:** define a estrutura do diretório `src/ui/` e as dependências de visualização | Helcio Nogueira | Definição do formato prioritário da banca do Desafio SONDA 2026 | **RESOLVIDA (Web App Python Streamlit — DEC-005)** |
| **PND-003** | Validação da hipótese de baixa integração entre sistemas no mercado | **Médio:** confirma a magnitude da dor relatada e calibra o discurso de valor | Helcio Nogueira | Realização de rodadas de validação com ao menos 2 a 3 profissionais de saneamento | **Aberta (Em andamento)** |
| **PND-004** | Acesso e autorização para uso de dados reais de rede na Etapa C | **Alto:** (crítico apenas para a Etapa C; não bloqueia Etapas A e B) | Helcio Nogueira | Acordo de confidencialidade/parceria com companhia de saneamento ou uso de base aberta calibrada | **Pendente de Etapa** |
| **PND-005** | Calibração dos limiares de atualidade (Freshness) para telemetria | **Médio:** afeta gatilhos de alerta de sensores desatualizados | Equipe Técnica / Helcio | Levantamento das rotinas de pooling típicas em SCADA de saneamento (proposta provisória: 2 horas) | **Em Análise** |
| **PND-006** | Aprovação dos pesos definitivos da fórmula de priorização preventiva | **Médio:** calibra o ranking visual de ativos para manutenção no MVP | Helcio Nogueira | Estudo aprofundado pelo Helcio sobre sensibilidade dos fatores operacionais | **ABERTA (Em estudo pelo Helcio — implementação mantém pesos configuráveis)** |
| **PND-007** | Escopo e viabilidade de modelagem de sensores acústicos | **Baixo:** acústica requer modelo complementar não nativo do EPANET | Equipe Técnica | Manter fora do MVP (Etapa A/B) e tratar no roadmap futuro | **Postergar para Etapa C** |
| **PND-008** | Formalização do horizonte temporal de modelos preditivos futuros | **Baixo:** (aplicável apenas para fases pós-MVP com Machine Learning) | Equipe Técnica | Definição rigorosa da janela temporal sem vazamento de dados pós-evento | **Postergar para Etapa C** |
| **PND-009** | Seleção de modelo e infraestrutura para Assistente de IA Local (Camada 5) | **Médio:** (não bloqueia MVP; afeta o incremento F09) | Helcio Nogueira | Escolha de runtime local e modelo balanceado em footprint | **RESOLVIDA (Ollama local com Nemotron 3 Nano 4B — DEC-010)** |

---

## 3. Detalhamento e Histórico de Resolução das Pendências

### PND-001: Usuário-Alvo e Mercado (Resolvida via DEC-012)
- **Decisão:** Aprovada a **Opção A** pelo Product Owner Helcio Nogueira.
- **Resolução:** O produto foca estritamente nos **profissionais técnicos e de engenharia de operadoras de saneamento básico (concessionárias estaduais, privadas e autarquias municipais)**. Afasta-se a presunção de operação direta por prefeituras.

### PND-002: Framework de Apresentação da Interface (Resolvida via DEC-005)
- **Decisão:** Aprovada a **Opção A** pelo Product Owner Helcio Nogueira.
- **Resolução:** Adoção de **Web App em Python com Streamlit**, unificando a stack em Python 3.12, acelerando o desenvolvimento e viabilizando a demonstração interativa no navegador.

### PND-006: Pesos da Fórmula de Priorização Preventiva (Em Aberto / Em Estudo)
- **Status Atual:** O Product Owner optou por estudar mais a fundo os fatores operacionais antes de fixar coeficientes definitivos.
- **Diretriz de Engenharia:** O serviço `PriorityCalculationService` implementará a fórmula de forma aberta e auditável, expondo os pesos como **parâmetros dinâmicos e configuráveis na interface da Tela 1**. Isso permite que o desenvolvimento avance imediatamente sem bloquear a entrega da funcionalidade F07.

### PND-009: Modelo e Runtime do Assistente de IA Local (Resolvida via DEC-010)
- **Decisão:** Aprovada a **Opção A** pelo Product Owner Helcio Nogueira.
- **Resolução:** Inferência 100% local via **Ollama**, utilizando o modelo **Nemotron 3 Nano 4B** (~2,8–2,9 GB de download). Garante privacidade total de dados críticos e execução fluida em computadores de demonstração.

