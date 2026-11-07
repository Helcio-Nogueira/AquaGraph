# F01 — Plano de Implementação: Integrar e Normalizar Dados Demonstrativos

## Estado vigente — integração complementar (2026-11-07, em revisão)

Recorte implementado de T01-04/06/07/08/10 e T03-01/02/03/05, conforme
[`contracts/integracao-mocks.md`](../../../contracts/integracao-mocks.md).
Não conclui integralmente essas tarefas nem F01/F02/F03 para todas as fontes.

- Entrada concreta: os cinco JSONs PND-019 e a referência Net3 com proveniência.
- `ComplementaryAdapter.load` retorna o DTO auxiliar IntegratedDataset: valida
  hashes/contagens, datas UTC, cronologia, dataclasses de manutenção e vínculos;
  preserva rejeitados, conflitos e registros sem vínculo no relatório.
- `prepare_complementary`/`import_complementary`, em integration_service.py,
  orquestram a ingestão idempotente no PostgreSQL real. Migração 003: tabelas
  complementares append-only e view restrita por replay/preparação/amostra.
- `NetworkQueryService` e `pipe_detail` compõem cadastro/histórico mock e
  hidráulica simulada liberada. UI Streamlit em implement/src/ui/app.py usa
  somente consultas pelo papel leitor; atualizar não avança o relógio.
- 168 registros importados, 117 tubulações; 9 testes novos e suíte completa com
  59 aprovados, zero ignorados. AppTest aprovado; inspeção visual no navegador
  não verificada. Manifesto e relatório:
  [`integration-mocks-postgres-validation.json`](../../../implement/data/environment/integration-mocks-postgres-validation.json),
  [`integration-mocks-postgresql.md`](../../../implement/reports/integration-mocks-postgresql.md).
- Pendentes: GIS/SCADA completos, mapa com CRS comprovado, timeline SCADA,
  controles visuais do relógio e funcionalidades completas das duas telas.
  O DTO auxiliar não exige geometria fictícia nem altera modelos canônicos.

## Componentes Afetados

| Componente | Status | Descrição |
|---|---|---|
| Serviço de integração complementar | **Implementado; em revisão** | Funções prepare_complementary/import_complementary; não existe classe DataIntegrationService multifonte completa |
| `ComplementaryAdapter` | **Implementado; em revisão** | Ingestão dos cinco JSONs PND-019 com relatório de qualidade |
| Inventário/topologia Net3 | **Implementado** | net3_inventory.py isola WNTR e normaliza diâmetro/extensão; séries hidráulicas têm importador próprio |
| `GISAdapter` | **Pendente** | GeoJSON/CRS comprovado ainda não disponível |
| `SCADAAdapter` | **Pendente** | Integração de telemetria ainda não implementada |
| `MaintenanceAdapter` genérico | **Pendente** | Recorte PND-019 de inspeções/intervenções atendido pelo ComplementaryAdapter |
| `HydraulicModelAdapter` genérico | **Pendente** | Referência Net3, preparação WNTR/EPANET e importador de séries implementados; adaptador multifonte canônico não concluído |
| Modelo de domínio / DataStore | **Implementados (T01-01/09)** | Dataclasses canônicas e armazenamento in-memory para testes; não são o banco operacional |
| Persistência complementar / UI de consulta | **Implementadas; em revisão** | Migração 003, NetworkQueryService e Streamlit/AppTest |

## Contratos

### Entrada

- Recorte implementado: mocks/net3-complementar/v1 conforme contrato auxiliar
  integracao-mocks.md, separado da referência e das séries hidráulicas.
- Planejamento multifonte: JSON/GeoJSON canônicos de contracts/README.md;
  diretórios GIS/SCADA/manutenção/hidráulica do catálogo não são entradas
  completas implementadas apenas por estarem especificados.

### Saída

- Recorte implementado: DTO auxiliar validado, relatório privado persistido e
  registros complementares consultáveis no PostgreSQL junto ao replay liberado.
- Planejamento multifonte: entidades canônicas completas; DataStore permanece
  infraestrutura de testes, sem substituir o PostgreSQL operacional.
- Relatório de importação contendo:
  - Contagens por entidade e por fonte
  - Registros rejeitados com motivo
  - Conflitos detectados com proveniência de cada lado
  - Registros sem vínculo entre fontes

## Dependências

| Dependência | Tipo | Status |
|---|---|---|
| `contracts/README.md` | Documento | Definido e aprovado |
| `mocks/README.md` | Catálogo; dataset PND-019 aprovado/versionado | `mocks/net3-complementar/v1` integrado ao PostgreSQL/UI nesta branch; GIS/SCADA e cenários completos do catálogo legado continuam planejados |
| Modelo de domínio (Python dataclasses) | Código | Implementado em T01-01; manutenção validada sem alterar seus contratos |
| `contracts/integracao-mocks.md` | Contrato auxiliar v1 | Implementação, migração 003, serviços, UI e testes sincronizados |

## Proposta multifonte original (planejamento; não descreve a fatia implementada)

O desenho abaixo é a proposta original para todas as fontes. A implementação
complementar vigente e suas diferenças estão explicitadas no início deste plano.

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
- `DataStore`: armazenamento em memória para testes de domínio; persistência
  operacional do replay e da integração complementar já implementada no
  PostgreSQL conforme os contratos específicos e docs/implantacao.md.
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
