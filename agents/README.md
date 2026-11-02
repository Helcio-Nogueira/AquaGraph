# AquaGraph — Papéis e Responsabilidades dos Agentes

Este documento define os cinco papéis de agente do projeto AquaGraph. Cada papel representa uma **fronteira de responsabilidade** — não necessariamente um agente separado em execução, mas um conjunto claro de arquivos, entregas e dependências.

O fluxo operacional de coordenação entre ferramentas, instâncias, branches,
worktrees, consumo e primeira rodada de tarefas está em
[`docs/coordenacao-agentes.md`](../docs/coordenacao-agentes.md). Esse guia não
cria um sexto papel: a coordenação permanece uma responsabilidade operacional
da instância designada, sem alterar as cinco fronteiras abaixo.

> **Caminhos (DEC-024, DEC-020 item 7) — atualizado em 2026-11-02:** `implement/` é a
> raiz Python. Os caminhos de código deste documento estão escritos a partir da raiz do
> repositório (`implement/src/**`, `implement/tests/**`); nas specs, planos e tasks,
> `src/…` e `tests/…` são relativos a `implement/`. O antigo `src/domain/models/**` é o
> módulo `implement/src/domain/models.py` mais os módulos irmãos de `implement/src/domain/`,
> e os componentes de UI ficam em `implement/src/ui/components/`
> (`docs/plano/02-arquitetura.md` §2.2.6). A tabela de propriedade foi completada pela
> DEC-020, item 7 (ver "Resumo de Propriedade de Arquivos").

---

## Diagrama de Dependências

```mermaid
flowchart TD
    PO["Product Owner\n(Helcio)"]
    A1["1. Especificação\ne Produto"]
    A2["2. Dados e\nIntegração"]
    A3["3. Interface"]
    A4["4. Simulação\ne Análise"]
    A5["5. Validação"]

    PO -- "decisões de produto" --> A1
    A1 -- "specs, contratos,\ncritérios de aceite" --> A2
    A1 -- "specs de comportamento" --> A3
    A1 -- "specs de análise" --> A4
    A2 -- "contratos de dados,\nadapters" --> A3
    A2 -- "contratos de dados,\nadapter WNTR" --> A4
    A2 -- "entregáveis para\nverificação" --> A5
    A3 -- "entregáveis para\nverificação" --> A5
    A4 -- "entregáveis para\nverificação" --> A5
    A1 -- "critérios de aceite" --> A5
```

> [!NOTE]
> As setas indicam fluxo de informação e dependência. Um agente só pode iniciar implementação quando os artefatos dos quais depende estiverem estáveis e aprovados.

---

## 1. Especificação e Produto

**Responsabilidade:** Requisitos, especificações, critérios de aceite e decisões de produto.

### Arquivos sob responsabilidade

| Caminho                | Conteúdo                                    |
|------------------------|---------------------------------------------|
| `docs/produto.md`      | Visão do produto, personas, proposta de valor |
| `docs/pendencias.md`   | Registro de pendências e bloqueios           |
| `docs/decisoes.md`     | Log de decisões técnicas e de produto        |
| `docs/roadmap.md`      | Roadmap de entregas e marcos                 |
| `docs/specs/**`        | Especificações detalhadas por funcionalidade |

### Dependências

- **Product Owner (Helcio)** para aprovação de decisões de produto e priorização.

### Arquivos que NÃO deve modificar

- `implement/src/**` — código de implementação pertence aos agentes 2, 3 e 4.
- `implement/tests/**` — testes pertencem ao agente 5.
- `contracts/**`, `mocks/**` — pertencem ao agente 2 (exceto para aprovar contratos propostos).

### Formato de entrega

- Especificações atualizadas com IDs de requisitos (ex.: `REQ-001`, `US-003`).
  Nota (DEC-020, item 6): esses exemplos são apenas ilustrativos; os IDs canônicos são os já em uso (RF-, RNF-, CA-, DEC-, PND-, Txx-yy, TNET3-xx, TOP-xx).
- Critérios de aceite escritos no formato **Given / When / Then**.
- Decisões documentadas em `docs/decisoes.md` com data, contexto, opções avaliadas e justificativa.

---

## 2. Dados e Integração

**Responsabilidade:** Contratos de dados, adaptadores, normalização, pipelines de importação e dados de mock.

### Arquivos sob responsabilidade

| Caminho                  | Conteúdo                                      |
|--------------------------|-----------------------------------------------|
| `contracts/**`           | Definições de contratos de dados (schemas)     |
| `mocks/**`               | Datasets de mock para testes e desenvolvimento |
| `implement/src/adapters/**`        | Adaptadores de entrada/saída (EPANET, CSV etc.)|
| `implement/src/domain/**` (`models.py` e módulos irmãos; DEC-024) | Modelos de domínio (entidades, value objects)  |

### Dependências

- **Agente 1 (Especificação e Produto)** para aprovação de contratos antes da implementação.

### Arquivos que NÃO deve modificar

- `docs/specs/**` — pertencem ao agente 1.
- `implement/src/ui/**`, `implement/src/ui/components/**` — pertencem ao agente 3.
- `implement/src/simulation/**`, `implement/src/analysis/**` — pertencem ao agente 4.
- `implement/tests/**` — pertencem ao agente 5.

### Formato de entrega

- Definições de contrato em formato estruturado (JSON Schema, dataclass tipada ou equivalente).
- Implementações de adaptadores com docstrings descrevendo entrada, saída e exceções.
- Datasets de mock documentados com descrição do cenário que representam.
- Evidência de validação de importação (ex.: log de registros importados, verificação de integridade).

---

## 3. Interface

**Responsabilidade:** Componentes de UI, mapas, gráficos e interações do usuário.

### Arquivos sob responsabilidade

| Caminho              | Conteúdo                                          |
|----------------------|---------------------------------------------------|
| `implement/src/ui/**`          | Páginas, layouts e lógica de apresentação          |
| `implement/src/ui/components/**`  | Componentes reutilizáveis (mapas, gráficos, filtros)|

### Dependências

- **Agente 2 (Dados e Integração)** para contratos de dados e adaptadores disponíveis.
- **Agente 1 (Especificação e Produto)** para especificações de comportamento e fluxos de usuário.

### Arquivos que NÃO deve modificar

- `contracts/**`, `mocks/**` — pertencem ao agente 2.
- `implement/src/adapters/**`, `implement/src/domain/**` — pertencem ao agente 2.
- `implement/src/simulation/**`, `implement/src/analysis/**` — pertencem ao agente 4.
- `docs/specs/**` — pertencem ao agente 1.
- `implement/tests/**` — pertencem ao agente 5.

### Formato de entrega

- Implementações de tela com referência ao ID da especificação atendida.
- Testes de componente (unitários ou de snapshot) quando aplicável.
- Evidência de interação (capturas de tela, gravações ou logs de eventos) demonstrando o comportamento especificado.

---

## 4. Simulação e Análise

**Responsabilidade:** Integração EPANET/WNTR, comparação de cenários, análise de posicionamento de sensores e scoring de prioridade.

### Fronteira obrigatória para F07 / DEC-008

O Papel 4 é o único responsável pela implementação do pipeline preditivo de risco de falhas (`PredictiveFailureModel` e `PriorityCalculationService`). Deve consumir somente os contratos do Modelo Digital fornecidos pelo Papel 2 e respeitar a especificação [`F07`](../docs/specs/F07-priorizacao-manutencao/spec.md):

- usar horizonte de previsão de 12 meses e divisão temporal sem *data leakage*;
- expor fatores explicativos e atributos ausentes em cada avaliação;
- aplicar o tratamento de incerteza cadastral sem reduzir artificialmente a prioridade;
- identificar saídas ilustrativas, não treinadas ou não validadas operacionalmente;
- não executar retreinamento automático no MVP e não sobrescrever o estado observado.

O Papel 4 não delega cálculo de risco à interface, ao Assistente de IA ou aos adaptadores de entrada. O uso de Random Forest ou análise de sobrevivência depende de dados históricos elegíveis e da dependência registrada na DEC-008; mocks não podem ser tratados como evidência de desempenho.

> **Atualização (2026-11-02):** Provisoriamente (DEC-047): RF treinado em base sintética rotulada, sem dados elegíveis; as métricas não são evidência de desempenho.

O Papel 3 apenas apresenta o contrato de avaliação na Tela 1. O Papel 5 valida a divisão temporal, o tratamento de lacunas, a explicabilidade e os critérios CA-009, sem substituir testes por uma demonstração visual.

### Arquivos sob responsabilidade

| Caminho                | Conteúdo                                            |
|------------------------|-----------------------------------------------------|
| `implement/src/simulation/**`    | Adaptador WNTR, execução de simulações, cenários    |
| `implement/src/analysis/**`      | Serviços de análise, scoring, comparação de cenários |

### Dependências

- **Agente 2 (Dados e Integração)** para contratos de dados e adaptador WNTR base.
- **Agente 1 (Especificação e Produto)** para especificações de análise e critérios de aceite.

### Arquivos que NÃO deve modificar

- `contracts/**`, `mocks/**` — pertencem ao agente 2.
- `implement/src/adapters/**`, `implement/src/domain/**` — pertencem ao agente 2.
- `implement/src/ui/**`, `implement/src/ui/components/**` — pertencem ao agente 3.
- `docs/specs/**` — pertencem ao agente 1.
- `implement/tests/**` — pertencem ao agente 5.

### Formato de entrega

- Adaptador de simulação com interface documentada (métodos, parâmetros, retornos).
- Serviços de análise com docstrings descrevendo algoritmo utilizado, entradas e saídas.
- Lógica de comparação de cenários com exemplos de uso.
- Evidência de execução (logs de simulação, métricas calculadas, gráficos gerados).

---

## 5. Validação

**Responsabilidade:** Estratégia de testes, verificação de aceite, testes de integração e garantia de qualidade.

### Arquivos sob responsabilidade

| Caminho              | Conteúdo                                            |
|----------------------|-----------------------------------------------------|
| `implement/tests/**`           | Testes unitários, de integração e de aceite          |
| `docs/validacao.md`  | Relatório de validação e cobertura                   |
| `docs/testing.md`    | Estratégia de testes, convenções e guia de execução  |

### Dependências

- **Todos os outros agentes** para entregáveis a serem verificados.
- **Agente 1 (Especificação e Produto)** para critérios de aceite (Given/When/Then).

### Arquivos que NÃO deve modificar

- `implement/src/**` — código de implementação pertence aos agentes 2, 3 e 4.
- `contracts/**`, `mocks/**` — pertencem ao agente 2.
- `docs/specs/**`, `docs/produto.md`, `docs/roadmap.md` — pertencem ao agente 1.

### Formato de entrega

- Implementações de teste com nomes descritivos seguindo a convenção `test_<funcionalidade>_<cenário>_<resultado_esperado>`.
- Evidência de execução (saída do pytest ou framework equivalente com contagem de passes/falhas).
- Relatórios de qualidade documentados em `docs/validacao.md` com data, escopo e resultados.
- Identificação clara de gaps de cobertura e recomendações.

---

## Resumo de Propriedade de Arquivos

| Diretório / Arquivo         | Agente Responsável         |
|-----------------------------|----------------------------|
| `docs/produto.md`           | 1. Especificação e Produto |
| `docs/pendencias.md`        | 1. Especificação e Produto |
| `docs/decisoes.md`          | 1. Especificação e Produto |
| `docs/roadmap.md`           | 1. Especificação e Produto |
| `docs/specs/**`             | 1. Especificação e Produto |
| `contracts/**`              | 2. Dados e Integração      |
| `mocks/**`                  | 2. Dados e Integração      |
| `implement/src/adapters/**`           | 2. Dados e Integração      |
| `implement/src/domain/**`      | 2. Dados e Integração      |
| `implement/src/ui/**`                 | 3. Interface               |
| `implement/src/ui/components/**`         | 3. Interface               |
| `implement/src/simulation/**`         | 4. Simulação e Análise     |
| `implement/src/analysis/**`           | 4. Simulação e Análise     |
| `implement/src/assistant/**`          | 4. Simulação e Análise (backend) / 3. Interface (UI) |
| `implement/tests/**`                  | 5. Validação               |
| `docs/validacao.md`         | 5. Validação               |
| `docs/testing.md`           | 5. Validação               |

### Complemento da propriedade (DEC-020, item 7 — provisória, aguarda ratificação do PO)

Esta tabela completa o resumo acima com os caminhos novos ou sem dono (C-30). Os caminhos `src/**` das specs e planos são lidos como `implement/src/**` (DEC-024).

| Caminho (novo ou sem dono) | Papel responsável |
|---|---|
| `AGENTS.md`, `README.md`, `CLAUDE.md`, `PLANO_MESTRE.md`, `docs/plano/**`, `PROJECT_STATE.md`, `.github/**`, `docs/arquitetura.md`, `docs/architecture/**`, `docs/requirements.md`, `docs/coordenacao-agentes.md`, `docs/development.md`, `docs/design/**` | 1 — Especificação e Produto |
| `implement/src/persistence/**`, `implement/src/replay/**`, `implement/src/config.py`, `implement/src/bootstrap.py`, `implement/src/observabilidade.py`, `implement/migrations/**`, `implement/alembic.ini`, `implement/config/**`, `implement/data/**`, `implement/tools/**` (inclui `tools/mockgen/`), `docs/dados.md`, `docs/implantacao.md`, `deploy/**`, `implement/requirements*.txt` (aprovação do Papel 1) | 2 — Dados e Integração |
| `implement/.streamlit/**` | 3 — Interface |
| `implement/src/tasks/**`; módulos analíticos de `implement/src/services/**` (`simulation_service.py`, `sensor_evaluation.py`, `priority_service.py`) | 4 — Simulação e Análise |
| Módulos de consulta, integração e campo de `implement/src/services/**` (`network_query.py`, `alert_service.py`, `integration_service.py`, `field_result_service.py`) | 2 — Dados e Integração |
| `implement/reports/**`, `docs/auditoria.md` | 5 — Validação |

Nesta execução, um executor único acumula os Papéis 1–5 e declara, em cada relatório de entrega, o papel exercido (DEC-020, item 1).

---

## Mapeamento das 6 Camadas de Referência para os Papéis

1. **Camada 1 (Fontes) & Camada 2 (Integração):** Sob tutela do **Papel 2 (Dados e Integração)**.
2. **Camada 3 (Modelo Digital):** Modelos definidos pelo **Papel 2**, validados pelo **Papel 1**.
3. **Camada 4 (Motores de Inteligência):** Diagnóstico, Observabilidade, Risco de Falhas e Simulação sob tutela do **Papel 4 (Simulação e Análise)**.
4. **Camada 5 (Assistente de IA Local):** Lógica e integração com LLM sob o **Papel 4**; painel visual de chat sob o **Papel 3 (Interface)**.
5. **Camada 6 (Interface AquaGraph):** Telas 1 e 2 sob tutela do **Papel 3 (Interface)**, consumindo serviços dos Papéis 2 e 4.

> [!CAUTION]
> **Distinção Fundamental de Papéis de IA:**
> Os agentes de implementação descritos neste documento são **agentes de desenvolvimento de software** (que executam no ambiente de engenharia para produzir código e testes). Eles **NÃO** se confundem com o **Assistente de IA do produto AquaGraph** (Camada 5), que é uma funcionalidade voltada ao operador final da aplicação para consulta e explicação de anomalias.

> [!WARNING]
> Cada agente deve respeitar estritamente os limites de propriedade. Modificações em arquivos de outro agente só são permitidas com coordenação explícita e registro em `docs/decisoes.md`.
