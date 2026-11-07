# F02 — Plano de Implementação: Consultar Rede por Setor

## Recorte implementado da Tela 1

implement/src/adapters/net3_inventory.py fornece extremos/vértices de Pipes;
NetworkQueryService.schematic_layout exige hash da rede igual ao snapshot.
implement/src/ui/schematic_map.py desenha polilinhas Plotly selecionáveis;
app.py gerencia uma seleção para mapa/lista/ficha/detalhe e fixa o snapshot até
atualização explícita. Callback de mapa recebe o ID em customdata, validado
contra Pipes do contexto; eventos anteriores não prevalecem sobre a lista.
O callback de lista é aplicado antes do redesenho do destaque.

A ficha fica ao lado do mapa, seletores técnicos em opções secundárias. Sem
leitura, a geometria permanece; sem traçado compatível, usa a lista. Composição
baseada em docs/design/frontend-reference.png, sem indicadores fictícios.
Tela 2 somente especificada em F05. O desenho genérico abaixo é planejamento
da feature completa, não afirmação de que seus componentes nominais existem.

## Componentes Afetados

| Componente | Status | Descrição |
|---|---|---|
| `MapViewer` | **Novo** | Componente de visualização de mapa com camadas, destaque de setor e exibição de trechos/sensores |
| `SectorDashboard` | **Novo** | Painel de indicadores do setor selecionado (sensores, alertas, ocorrências) |
| `NetworkQueryService` | **Novo** | Serviço de consulta à rede: listagem de setores e detalhamento por setor |

## Contratos

### Serviços

```
NetworkQueryService.get_sectors() -> list[SectorSummary]
NetworkQueryService.get_sector_detail(sector_id: str) -> SectorDetail
```

### Estruturas de dados

```
SectorSummary:
  id: str
  nome: str
  num_sensores: int
  num_alertas: int
  num_ocorrencias_abertas: int

SectorDetail:
  setor: Setor
  trechos: list[Trecho]
  nos: list[Nó]
  sensores: list[Sensor]
  ocorrencias: list[Ocorrência]
  alertas: list[Alerta]
```

### Tipos de alerta derivados

| Tipo | Condição |
|---|---|
| Sensor sem comunicação | `sensor.status_comunicacao != "ativo"` |
| Leitura desatualizada | `leitura.atualidade == "desatualizada"` |
| Ocorrência aberta | `ocorrencia.status in ("detectada", "em_investigacao")` |

## Dependências

| Dependência | Tipo | Status |
|---|---|---|
| F01 (dados carregados) | Feature | Pré-requisito |
| DEC-005 (framework de interface) | Decisão | **Aceita (Streamlit)** |

## Proposta Técnica

### Backend (NetworkQueryService)

- Módulo Python que consulta o `DataStore` (criado em F01).
- Filtros por `setor_id` para todas as entidades (trechos, nós, sensores, ocorrências).
- Alertas são **derivados** a partir dos dados no momento da consulta:
  - Sensores com `status_comunicacao != "ativo"`.
  - Leituras com `atualidade = "desatualizada"`.
  - Ocorrências com status aberto.

### Frontend (MapViewer + SectorDashboard)

- Implementação baseada em **Streamlit** (DEC-005) em `src/ui/`.
- Visualização do mapa interativo com Folium / Pydeck integrado ao Streamlit.
- Sincronização: a seleção de setor dispara atualização em todos os componentes visuais (mapa, painel, lista de ocorrências, resumo de alertas).

### Fluxo de interação

```mermaid
sequenceDiagram
    actor U as Usuário
    participant M as MapViewer
    participant D as SectorDashboard
    participant S as NetworkQueryService
    participant DS as DataStore

    U->>M: Seleciona o setor Net3
    M->>S: get_sector_detail("net3")
    S->>DS: Consulta trechos, nós, sensores, ocorrências
    DS-->>S: Dados filtrados
    S->>S: Deriva alertas
    S-->>M: SectorDetail
    M->>M: Centraliza mapa, destaca limites, exibe trechos/sensores
    M->>D: Atualiza painel com SectorDetail
    D->>D: Exibe indicadores, ocorrências, alertas
```

## Validação

| Tipo | Descrição | Resultado Esperado |
|---|---|---|
| Unitário | Carregar o modelo Net3 | Todos os elementos da Net3 pertencem ao único setor demonstrativo |
| Unitário | Consultar o setor Net3 | Não há subsetores Alpha/Beta nem dados de outra rede |
| Unitário | Setor sem sensores | Retorna lista vazia de sensores (não erro) |
| Integração | Troca de setor end-to-end | Mapa, painel e listas sincronizados com novo setor |
