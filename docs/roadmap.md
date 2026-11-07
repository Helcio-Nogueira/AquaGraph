# AquaGraph — Roadmap de Desenvolvimento e Entregas

| Campo | Valor |
|---|---|
| **Projeto** | AquaGraph |
| **Responsável** | Helcio Nogueira |
| **Metodologia** | SDD — Spec-Driven Development |
| **Status** | Planejamento Estruturado por Etapas |

---

## 1. Visão Geral das Etapas

O desenvolvimento do AquaGraph é estruturado em três etapas consecutivas de validação progressiva:

```mermaid
flowchart LR
    subgraph EA ["Etapa A: Protótipo Navegável com Mocks"]
        direction TB
        F01["F01: Integração Dados"] --> F02["F02: Consulta Setor"]
        F02 --> F03["F03: Inspeção Trecho"]
        F03 --> F07["F07: Priorização"]
        F03 --> F04["F04: Investigação"]
        F04 --> F05["F05: Comparação Cenários"]
        F05 --> F06["F06: Avaliação Sensores"]
        F04 --> F08["F08: Registro Campo"]
    end

    subgraph EB ["Etapa B: Evolução e validação"]
        direction TB
        EB1["WNTRSimulationAdapter"] --> EB2["Execução Real .INP / EPANET"]
        EB2 --> EB3["Diferenciação Visual Calculado vs Ilustrativo"]
    end

    subgraph EC ["Etapa C: Possível integração futura"]
        direction TB
        EC1["Carga Real GIS / SCADA"] --> EC2["Calibração de Modelos"]
        EC2 --> EC3["Avaliação Estatística / Preditiva"]
    end

    EA --> EB --> EC
```

---

## 2. Etapa A — Protótipo Navegável com Mocks (Escopo Atual do MVP)

### 2.1 Objetivo Operacional
Construir uma vertical slice completa, navegável e demonstrável com duas telas conectadas, cobrindo o fluxo operacional ponta a ponta: **Detecta $\to$ Localiza $\to$ Investiga $\to$ Prioriza $\to$ Aprende**.

### 2.2 Recorte Inicial do MVP
- **Um setor demonstrativo:** A Net3 completa será o único setor operacional do MVP. Não haverá particionamento interno em Alpha, Beta ou subsetores derivados.
- **Duas Telas Principais Conectadas:**
  - *Tela 1: Monitoramento e Diagnóstico* (com priorização preventiva integrada).
  - *Tela 2: Simulação e Planejamento de Sensores* (cenários operacionais e posicionamento virtual).
- **Tela 1:** Consulta uma reprodução temporal determinística de resultados Net3/WNTR previamente preparados e persistidos. A mudança observada é a posição temporal liberada, não um recálculo a cada consulta.
- **Tela 2:** Executa cenários modificados pelo usuário sob solicitação, a partir de uma referência ou snapshot identificado. Seus resultados não entram na reprodução da Tela 1.
- **Resultados ilustrativos identificados:** Só são usados como fallback quando não houver resultado Net3/WNTR identificável, com o rótulo `ILUSTRATIVO`.
- **Mock data complementar:** Atributos ausentes da Net3, como material, idade, profundidade, histórico de manutenção e vazamentos, são sintéticos e separados do modelo hidráulico.
- **Modelo Preditivo Auditável:** A priorização preventiva usa o modelo aprovado na DEC-008, com fatores explicáveis, horizonte de 12 meses, validação temporal e incerteza cadastral explicitada; mocks não são evidência de treinamento ou calibração operacional.
- **Estado de implementação (2026-11-07, recorte Tela 1 em revisão):** Referência Net3, séries preparadas e replay PostgreSQL local validados; PND-019 aprovada em `242c79e`, integração complementar em `ec52038`. Nesta branch, 168 registros/117 tubulações são consultados com o replay liberado. A Tela 1 apresenta mapa esquemático com vértices, ficha lateral e “Ver mais opções” para detalhe no mesmo snapshot fixo até atualização explícita. Seleção por mapa/lista e retorno preservam trecho/instante; leituras ausentes não removem a geometria. Suíte atual: 65 testes PostgreSQL/AppTest aprovados, zero ignorados; [manifesto](../implement/data/environment/tela1-monitoramento-validation.json) e [relatório Tela 1](../implement/reports/tela1-monitoramento.md). Eventos Plotly simulados no AppTest não são cliques físicos; acesso ao navegador indisponível, sem aceite visual. GIS/SCADA completos, mapa cartográfico/CRS, timeline SCADA, controles visuais do relógio, F07/F10 e implantação externa permanecem pendentes. Tela 2 somente especificada em T05-08–12, incluindo reconstituição/equivalência de estado hidráulico e comparação isolada a partir da origem fixa. Não se declara F01/F02/F03 completas.

---

## 3. Matriz de Funcionalidades e Sequência de Implementação

| ID | Funcionalidade | Descrição Sucinta | Dependências |
|---|---|---|---|
| **F01** | Integrar e normalizar dados demonstrativos | Carga de mocks GIS, SCADA, Manutenção e Modelo com mapeamento de IDs e detecção de conflitos | Contratos de Dados (`contracts/README.md`) |
| **F02** | Consultar rede por setor | Navegação geográfica por setor, mapa com filtros sincronizados, indicadores e alertas | F01 |
| **F03** | Inspecionar trecho e leituras | Painel de detalhes do trecho, atributos cadastrais, dados nas extremidades e histórico temporal | F01, F02 |
| **F07** | Priorizar inspeções e manutenção | Cálculo de ranking transparente na Tela 1 tratando incerteza e fatores ausentes | F01, F02 |
| **F04** | Investigar ocorrência | Diagnóstico com evidências, hipóteses concorrentes, trechos candidatos e ação "Investigar no simulador" | F01, F02, F03 |
| **F05** | Comparar cenários | Tela 2: Clonagem imutável de cenários, simulação hipotética e visualização de diferenças | F01, F04 |
| **F06** | Avaliar pontos de medição | Posicionamento de sensor virtual e cálculo de ganho de discriminação | F05 |
| **F08** | Registrar resultados de campo | Registro de laudos de inspeção e intervenção, atualizando estados e fechando o ciclo "Aprende" | F01, F04 |
| **F09** | Assistente de IA Contextual (LLM Local) | Explicação de diagnósticos, resumos de ativos e apoio a cenários (Incremento Separado / Opcional) | F01 a F08, DEC-009 |
| **F10** | Detecção e localização experimental | Detector de possíveis vazamentos atuais e ranking de candidatos, separado da previsão F07 | F01, F04, F05 |

### Ordem Recomendada de Execução:
1. **F01** $\to$ Fundacional (unifica os dados e habilita todas as demais).
2. **F02** $\to$ Primeira visualização funcional (mapa e seleção de setor).
3. **F03** $\to$ Inspeção detalhada de tubulações e sensores.
4. **F07** $\to$ Priorização preventiva na Tela 1 (agrega valor imediato de negócio).
5. **F04** $\to$ Investigação de ocorrências e hipóteses.
6. **F05** $\to$ Tela 2 e comparação de cenários hidráulicos.
7. **F06** $\to$ Planejamento e posicionamento de sensores virtuais.
8. **F08** $\to$ Registro de inspeções de campo e aprendizado histórico.
9. **F09** $\to$ Assistente de IA (adicionado como camada de suporte cognitivo após as telas e serviços estarem estáveis).
10. **F10** $\to$ Detecção/localização experimental com dados e cenários independentes; pode avançar após os contratos de medição da F01.

---

## 4. Incremento de Implantação — VPS e Processamento Persistente

Antes ou em paralelo à integração hidráulica, implementar a fila persistente, worker, PostgreSQL, agendador controlado, artefatos e observabilidade descritos em [docs/implantacao.md](implantacao.md). A disponibilidade de um mês só começa após a disponibilização efetiva aos avaliadores.

## 5. Etapa B — Evolução e validação hidráulica

### 4.1 Objetivo
Preparar e validar a base fixa Net3, ampliar cenários calculados e verificar a reprodução temporal via WNTR/EPANET.

### 4.2 Escopo
- Implementação completa do `WNTRSimulationAdapter`, incluindo manifesto, hash, inspeção e exportação de resultados.
- Execução de simulações em regime permanente e período estendido (EPS).
- Suporte a cenários dinâmicos de quebra, vazamento em orifício e manobras de válvulas reais.
- Diferenciação visual clara entre simulação calculada (`calculado_wntr`) e ilustrativa.
- Inspeção da Net3 deve preceder sua utilização: origem, hash, unidades, elementos, condições de contorno e alterações experimentais serão registrados. Sem o `.inp`, a tarefa permanece bloqueada.

---

## 6. Etapa C — Possível integração futura

### 5.1 Objetivo
Avaliar futuramente, mediante dados autorizados, conexão com redes reais de concessionárias. Isso não é requisito de construção do MVP.

### 5.2 Escopo
- Importação de bases geográficas corporativas (ArcGIS/QGIS/PostGIS).
- Conexão read-only com historiadores de telemetria SCADA (PI System, Elipse, etc.).
- Calibração de rugosidade e padrões de consumo no WNTR.
- Avaliação temporal rigorosa de modelos estatísticos e preditivos para antecipação de falhas.
