# F01 — Plano de Implementação: Integrar e Normalizar Dados Demonstrativos

## Componentes Afetados

| Componente | Status | Descrição |
|---|---|---|
| `DataIntegrationService` | **Novo** | Orquestrador do processo de carga, normalização, mapeamento e detecção de conflitos |
| `GISAdapter` | **Novo** | Adaptador para leitura de arquivos GeoJSON do sistema GIS |
| `SCADAAdapter` | **Novo** | Adaptador para leitura de arquivos JSON do sistema SCADA |
| `MaintenanceAdapter` | **Novo** | Adaptador para leitura de arquivos JSON do sistema de Manutenção |
| `HydraulicModelAdapter` | **Novo** | Adaptador para leitura de arquivos JSON do modelo hidráulico |
| Modelo de domínio | **Novo** | Dataclasses: `Setor`, `Nó`, `Trecho`, `Sensor`, `Leitura`, `EventoOperacional`, `Ocorrência`, `Inspeção`, `Intervenção` |
| `DataStore` | **Novo** | Armazenamento in-memory (dicionários indexados por ID) para o MVP |

## Contratos

### Entrada

- Arquivos JSON/GeoJSON por fonte, conforme definido em `contracts/README.md`.
- Cada fonte possui diretório próprio em `mocks/` (`mocks/gis/`, `mocks/scada/`, `mocks/manutencao/`, `mocks/hidraulica/`).

### Saída

- Modelo unificado carregado em memória via `DataStore`.
- Relatório de importação contendo:
  - Contagens por entidade e por fonte
  - Registros rejeitados com motivo
  - Conflitos detectados com proveniência de cada lado
  - Registros sem vínculo entre fontes

## Dependências

| Dependência | Tipo | Status |
|---|---|---|
| `contracts/README.md` | Documento | Definido e aprovado |
| `mocks/README.md` | Catálogo; enriquecimento PND-019 concreto | `mocks/net3-complementar/v1` contém atributos/histórico/inventário acústico auxiliares; GIS, SCADA e cenários do catálogo legado continuam planejados. Adaptadores ainda precisam integrar esses artefatos sem inventar geometrias |
| Modelo de domínio (Python dataclasses) | Código | Será criado como primeira tarefa (T01-01) |

## Proposta Técnica

### Estrutura de módulos

```
src/
├── domain/
│   └── models.py              # Dataclasses do modelo de domínio
├── adapters/
│   ├── base_adapter.py        # Interface comum: load(path) -> list[DomainEntity]
│   ├── gis_adapter.py         # Adaptador GIS (GeoJSON)
│   ├── scada_adapter.py       # Adaptador SCADA (JSON)
│   ├── maintenance_adapter.py # Adaptador Manutenção (JSON)
│   └── hydraulic_adapter.py   # Adaptador Modelo Hidráulico (JSON)
├── services/
│   ├── integration_service.py # Orquestração: carga → normalização → mapeamento → conflitos
│   └── normalization.py       # Normalização de unidades e datas
└── persistence/
    └── data_store.py          # Dicionários in-memory indexados por ID
```

### Fluxo de integração

```mermaid
flowchart TD
    A["Arquivos Mock (GIS, SCADA, Manutenção, Hidráulico)"] --> B["Adaptadores (load)"]
    B --> C["Validação contra contrato"]
    C --> D["Normalização de unidades e datas"]
    D --> E["Mapeamento de identificadores"]
    E --> F["Detecção de conflitos"]
    F --> G["DataStore (in-memory)"]
    F --> H["Relatório de importação (JSON)"]
    C -->|Rejeitados| H
```

### Decisões técnicas

- Cada adaptador implementa interface comum: `load(path) -> list[DomainEntity]`.
- `DataIntegrationService` orquestra o fluxo completo: carrega cada fonte, normaliza, mapeia IDs, detecta conflitos.
- `DataStore`: armazenamento em memória para testes de domínio; a persistência
  operacional do replay será implementada no PostgreSQL conforme a arquitetura
  e `docs/implantacao.md`.
- Relatório de importação como dataclass serializada em JSON.

## Alternativas Consideradas

| Alternativa | Decisão | Justificativa |
|---|---|---|
| Banco de dados SQLite | **Descartado para o replay operacional** | O MVP requer PostgreSQL para separar referência completa, amostras liberadas e cursor de reprodução; SQLite permanece aceitável apenas para testes locais isolados |
| Pandas DataFrames direto | **Descartado como primário** | Menor tipagem; preferir dataclasses com conversão para pandas quando necessário |

## Validação

| Tipo | Descrição | Resultado Esperado |
|---|---|---|
| Unitário | Teste de cada adaptador com arquivo mock mínimo | Adaptador retorna entidades válidas do tipo correto |
| Integração | Carregar todas as fontes, verificar contagens e mapeamentos | Modelo unificado com contagens corretas e mapeamentos entre fontes |
| Conflito | Fontes com dados divergentes para mesmo ativo | Conflitos registrados no relatório com proveniência de cada lado |
| Reprocessamento | Carregar mesma fonte duas vezes | Sem duplicatas no DataStore |
