# F01 — Tarefas: Integrar e Normalizar Dados Demonstrativos

> **Caminhos relativos a `implement/` (DEC-024).** `src/…` = `implement/src/…` e `tests/…` = `implement/tests/…`; os componentes de UI citados como `src/ui/<componente>.*` ficam em `implement/src/ui/components/<componente>.py`; `contracts/` e `mocks/` continuam na raiz do repositório (`docs/plano/02-arquitetura.md` §2.2.6).

## Quadro de Tarefas

| ID | Tarefa | Responsável | Dependência | Arquivos Esperados | Evidência de Conclusão |
|---|---|---|---|---|---|
| T01-01 | Definir modelo de domínio Python (dataclasses) para todas as entidades | Dados e Integração | `contracts/README.md` | `src/domain/models.py` | Classes compilam, campos correspondem ao contrato |
| T01-02 | Implementar GISAdapter (leitura de GeoJSON mock) | Dados e Integração | T01-01, `mocks/gis/` | `src/adapters/gis_adapter.py` | Teste carrega mock e retorna entidades válidas |
| T01-03 | Implementar SCADAAdapter (leitura de JSON mock) | Dados e Integração | T01-01, `mocks/scada/` | `src/adapters/scada_adapter.py` | Teste carrega mock e retorna leituras válidas |
| T01-04 | Implementar MaintenanceAdapter | Dados e Integração | T01-01, `mocks/manutencao/` | `src/adapters/maintenance_adapter.py` | Teste carrega mock e retorna inspeções/intervenções |
| T01-05 | Implementar HydraulicModelAdapter | Dados e Integração | T01-01, `mocks/hidraulica/` | `src/adapters/hydraulic_adapter.py` | Teste carrega mock cenários e resultados |
| T01-06 | Implementar DataIntegrationService | Dados e Integração | T01-02 a T01-05 | `src/services/integration_service.py` | Teste integra todas as fontes, gera relatório |
| T01-07 | Implementar detecção de conflitos e registros sem vínculo | Dados e Integração | T01-06 | (mesmo arquivo de T01-06) | Teste com dados conflitantes e sem correspondência |
| T01-08 | Implementar normalização de unidades e datas | Dados e Integração | T01-06 | `src/services/normalization.py` | Teste converte unidades conforme padrão |
| T01-09 | Implementar DataStore in-memory | Dados e Integração | T01-01 | `src/persistence/data_store.py` | Teste armazena e recupera entidades por ID |
| T01-10 | Teste de integração completo com todos os mocks | Validação | T01-06 a T01-09 | `tests/test_integration.py` | Todas as fontes carregadas, contagens corretas, conflitos detectados |

## Diagrama de Dependências

```mermaid
flowchart TD
    T01_01["T01-01: Modelo de domínio"]
    T01_02["T01-02: GISAdapter"]
    T01_03["T01-03: SCADAAdapter"]
    T01_04["T01-04: MaintenanceAdapter"]
    T01_05["T01-05: HydraulicModelAdapter"]
    T01_06["T01-06: DataIntegrationService"]
    T01_07["T01-07: Conflitos e sem vínculo"]
    T01_08["T01-08: Normalização"]
    T01_09["T01-09: DataStore"]
    T01_10["T01-10: Teste de integração"]

    T01_01 --> T01_02
    T01_01 --> T01_03
    T01_01 --> T01_04
    T01_01 --> T01_05
    T01_01 --> T01_09
    T01_02 --> T01_06
    T01_03 --> T01_06
    T01_04 --> T01_06
    T01_05 --> T01_06
    T01_06 --> T01_07
    T01_06 --> T01_08
    T01_06 --> T01_10
    T01_07 --> T01_10
    T01_08 --> T01_10
    T01_09 --> T01_10
```
