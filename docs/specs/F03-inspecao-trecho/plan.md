# F03 — Plano de Implementação: Inspecionar Trecho e Leituras

## Recorte implementado — ficha e detalhe da Tela 1

app.py reaproveita render_full_detail e consome pipe_detail(snapshot, pipe_id,
layout) de implement/src/services/network_query.py. O retorno associa os nós
pelos endpoints da ligação, cadastro ou traçado; sem leitura da ligação, não
infere vazão/velocidade. IDs dos nós continuam disponíveis para rotular pressões.
“Ver mais opções” e “Voltar ao mapa” alteram só o estado de navegação, mantendo
selected_pipe e snapshot. Snapshot novo é obtido somente ao trocar contexto ou
atualizar explicitamente. Não há consulta de resultado futuro nem cálculo na UI.

Contrato auxiliar integracao-mocks.md 1.1 e DEC-022. Gráfico de leituras SCADA,
frescor e funções completas F03 seguem pendentes. A descrição canônica original
abaixo permanece planejamento; não implica existência de get_pipe_detail ou
PipeInspector nominais no recorte atual.

## Componentes Afetados

| Componente | Status | Descrição |
|---|---|---|
| `PipeInspector` | **Novo** | Componente de interface para exibição de detalhes completos do trecho |
| `NetworkQueryService` | **Extensão** | Novo método `get_pipe_detail()` para consulta detalhada de trecho |

## Contratos

### Serviços

```
NetworkQueryService.get_pipe_detail(pipe_id: str) -> PipeDetail
```

### Estruturas de dados

```
PipeDetail:
  trecho: Trecho
  nos_extremidade: list[Nó]          # exatamente 2: montante e jusante
  sensores_proximos: list[Sensor]
  leituras_recentes: list[Leitura]
  historico_intervencoes: list[Intervenção]
  dados_hidraulicos: DadosHidraulicos

DadosHidraulicos:
  pressao_montante: ValorComOrigem | None
  pressao_jusante: ValorComOrigem | None
  vazao: ValorComOrigem | None
  velocidade: ValorComOrigem | None

ValorComOrigem:
  valor: float
  unidade: str
  origem: str          # "medida" | "estimada" | "simulada" | "ilustrativa"
  atualidade: str      # "atual" | "desatualizada"
  timestamp: str       # ISO 8601 UTC
```

## Dependências

| Dependência | Tipo | Status |
|---|---|---|
| F01 (dados carregados) | Feature | Pré-requisito |
| F02 (seleção de setor) | Feature | Pré-requisito |
| DEC-005 (framework de interface) | Decisão | **Aceita (Streamlit)** |

## Proposta Técnica

### Assembly de dados (PipeDetail)

O método `get_pipe_detail()` monta o `PipeDetail` consultando o `DataStore`:

1. **Trecho**: dados cadastrais do trecho pelo ID.
2. **Nós de extremidade**: nó montante e nó jusante a partir das referências do trecho.
3. **Sensores próximos**: sensores associados ao trecho ou aos seus nós.
4. **Leituras recentes**: leituras dos sensores associados, ordenadas por timestamp.
5. **Histórico de intervenções**: intervenções registradas para o trecho.
6. **Dados hidráulicos**: composição de pressão (dos nós) com vazão e velocidade (do trecho), cada valor com sua origem e atualidade.

### Dados hidráulicos

- **Pressão** é propriedade dos **nós** (montante e jusante).
- **Vazão** e **velocidade** são propriedades do **trecho**.
- A composição respeita a representação hidráulica correta.

### Timeline de leituras

- Gráfico temporal com leituras dos sensores do trecho e seus nós.
- Cada ponto exibe:
  - Valor
  - Origem (medida, estimada, simulada, ilustrativa)
  - Atualidade (atual, desatualizada)
  - Qualidade

### Fluxo de montagem

```mermaid
flowchart TD
    A["get_pipe_detail(pipe_id)"] --> B["DataStore: Trecho"]
    A --> C["DataStore: Nós (montante, jusante)"]
    A --> D["DataStore: Sensores do trecho/nós"]
    A --> E["DataStore: Leituras recentes"]
    A --> F["DataStore: Intervenções"]
    B --> G["PipeDetail"]
    C --> G
    C --> H["DadosHidraulicos: pressão dos nós"]
    B --> I["DadosHidraulicos: vazão e velocidade do trecho"]
    H --> G
    I --> G
    D --> G
    E --> G
    F --> G
```

## Validação

| Tipo | Descrição | Resultado Esperado |
|---|---|---|
| Unitário | Trecho completo: todos os campos presentes | `PipeDetail` retornado com todos os campos preenchidos e origens corretas |
| Unitário | Trecho incompleto (CA-002) | Campos desconhecidos marcados como `null` com `qualidade_cadastro = "parcial"` ou `"desconhecido"` |
| Unitário | Leitura desatualizada (CA-003) | Leituras com `atualidade = "desatualizada"` preservam valor e origem |
| Interface | Exibição de "Desconhecido" | Campos `null` renderizados como "Desconhecido" na interface, não como vazio ou zero |
