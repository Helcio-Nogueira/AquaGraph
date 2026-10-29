# F04 — Plano de Implementação: Investigar Ocorrência

## Componentes Afetados

| Componente | Status | Descrição |
|---|---|---|
| `OccurrenceInvestigator` | **Novo** | Componente de interface para exibição do painel de investigação completo |
| `NetworkQueryService` | **Extensão** | Novo método `get_occurrence_detail()` para consulta detalhada de ocorrência |

## Contratos

### Serviços

```
NetworkQueryService.get_occurrence_detail(occurrence_id: str) -> OccurrenceDetail
```

### Estruturas de dados

```
OccurrenceDetail:
  ocorrencia: Ocorrência
  evidencias: list[Evidencia]
  hipoteses: list[Hipotese]
  trechos_candidatos: list[TrechoCandidato]
  recomendacoes: list[Recomendacao]

Evidencia:
  tipo: str                  # "leitura_anomala" | "evento_operacional" | "informacao_ausente"
  descricao: str
  sensor_id: str | None
  leitura_id: str | None
  valor: float | None
  desvio: float | None
  timestamp: str | None      # ISO 8601 UTC

Hipotese:
  descricao: str
  evidencias_favor: list[str]
  evidencias_contra: list[str]
  informacoes_ausentes: list[str]

TrechoCandidato:
  trecho_id: str
  justificativa: str

Recomendacao:
  tipo: str                  # "investigar_simulador" | "inspecao_campo" | "adicionar_medicao"
  descricao: str
  evidencias_suporte: list[str]
  limitacoes: list[str]
  informacoes_ausentes: list[str]
```

## Dependências

| Dependência | Tipo | Status |
|---|---|---|
| F01 (dados carregados) | Feature | Pré-requisito |
| F02 (consulta por setor) | Feature | Pré-requisito |
| F03 (inspeção de trecho) | Feature | Pré-requisito |
| F05 (simulador — para ação "Investigar no simulador") | Feature | Dependência para navegação |
| DEC-005 (framework de interface) | Decisão | **Aceita (Streamlit)** |

## Proposta Técnica

### Dados de investigação no MVP

No MVP, hipóteses, evidências e recomendações fazem parte dos **dados mock** e não são geradas algoritmicamente. O `OccurrenceInvestigator` exibe o contexto de investigação pré-configurado nos arquivos de mock.

### Fluxo de investigação

```mermaid
sequenceDiagram
    actor U as Usuário
    participant L as Lista de Alertas / Mapa
    participant OI as OccurrenceInvestigator
    participant NQ as NetworkQueryService
    participant DS as DataStore

    U->>L: Seleciona ocorrência
    L->>NQ: get_occurrence_detail(occurrence_id)
    NQ->>DS: Consulta ocorrência, evidências, hipóteses, trechos, recomendações
    DS-->>NQ: Dados da ocorrência
    NQ-->>OI: OccurrenceDetail
    OI->>OI: Exibe painel de investigação
    OI->>OI: Destaca trechos candidatos no mapa

    alt Investigar no simulador
        U->>OI: Clica "Investigar no simulador"
        OI->>OI: Prepara contexto (occurrence_id, trechos, hipóteses)
        OI-->>U: Navega para Tela 2 (F05) com contexto
    end
```

### Navegação para o simulador

- A ação "Investigar no simulador" transfere o contexto da ocorrência como semente de cenário para F05.
- O contexto inclui: ID da ocorrência, trechos candidatos e hipóteses ativas.

## Validação

| Tipo | Descrição | Resultado Esperado |
|---|---|---|
| Unitário | Ocorrência com hipóteses indistinguíveis (CA-007) | Indicação explícita de que hipóteses são indistinguíveis com evidências disponíveis |
| Unitário | Ocorrência com evidências e informações ausentes | Todas as categorias exibidas: evidências a favor, contra, informações ausentes |
| Integração | Ação "Investigar no simulador" | Contexto da ocorrência transferido corretamente para F05 |
