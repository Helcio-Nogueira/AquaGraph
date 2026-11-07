# F01 — Tarefas: Integrar e Normalizar Dados Demonstrativos

## Estado verificado em 2026-11-07

**2 concluídas, 6 parciais, 2 pendentes. F01 multifonte não está concluída.**
Concluída significa que a condição da tarefa foi atendida; parcial identifica
somente um recorte entregue; pendente não possui implementação que atenda sua
condição integral. Aprovação de requisito não altera esses estados.

Os caminhos previstos na tabela são o planejamento original, não prova de que
esses arquivos/classes existem. Código real está sob implement/. As dependências
e o diagrama descrevem a conclusão multifonte; a fatia complementar foi entregue
por contrato auxiliar, sem eliminar as lacunas GIS/SCADA ou alterar IDs de tarefas.

Evidências: **E1**, preparação hidráulica Net3 na main; **E2**, domínio/DataStore,
replay e testes da main, com
[manifesto schema 2](../../../implement/data/environment/replay-postgres-validation-schema-v2.json)
(43 testes aprovados, zero ignorados); **E3**, gerador/dataset PND-019 aprovado
em 242c79e; **E4**, integração aprovada ec52038, branch
feature/f01-integracao-mocks-postgresql-ui, ainda não incorporada à main.
E4 contém contracts/integracao-mocks.md, test_mock_integration.py e relatório
implement/reports/integration-mocks-postgresql.md: 168 registros/117 tubulações,
9 testes novos e suíte de 59 sem ignorados. Não são novos testes desta edição.
O plano F01 atualizado nessa feature reconhece explicitamente o recorte auxiliar;
o plano ainda presente na main é o desenho multifonte original.
Veja também [testing.md](../../testing.md) e [validacao.md](../../validacao.md).

## Quadro de Tarefas

| ID | Tarefa | Responsável | Dependência | Arquivos previstos originalmente | Condição de conclusão integral | Estado | Cobertura existente / pendência |
|---|---|---|---|---|---|---|---|
| T01-01 | Definir modelo de domínio Python (dataclasses) para todas as entidades | Dados e Integração | `contracts/README.md` | `src/domain/models.py` | Classes compilam, campos correspondem ao contrato | **Concluída** | Na main: implement/src/domain/models.py; testes de domínio/DataStore e incerteza (E2). Não exige mocks para concluir o modelo. |
| T01-02 | Implementar GISAdapter (leitura de GeoJSON mock) | Dados e Integração | T01-01, `mocks/gis/` | `src/adapters/gis_adapter.py` | Teste carrega mock e retorna entidades válidas | **Pendente** | GISAdapter e entradas GeoJSON/CRS comprovado ausentes; inventário Net3 não é um GISAdapter. |
| T01-03 | Implementar SCADAAdapter (leitura de JSON mock) | Dados e Integração | T01-01, `mocks/scada/` | `src/adapters/scada_adapter.py` | Teste carrega mock e retorna leituras válidas | **Pendente** | SCADAAdapter e séries SCADA com contrato completo ausentes; resultados EPANET não são telemetria medida. |
| T01-04 | Implementar MaintenanceAdapter | Dados e Integração | T01-01, `mocks/manutencao/` | `src/adapters/maintenance_adapter.py` | Teste carrega mock e retorna inspeções/intervenções | **Parcial** | E4: implement/src/adapters/complementary_adapter.py carrega/valida inspeções e intervenções PND-019. Pendente: MaintenanceAdapter genérico e demais fontes de manutenção. |
| T01-05 | Implementar HydraulicModelAdapter | Dados e Integração | T01-01, `mocks/hidraulica/` | `src/adapters/hydraulic_adapter.py` | Teste carrega mock cenários e resultados | **Parcial** | Na main: preparação/importação de séries Net3 em implement/src/simulation/preparation.py e implement/src/replay/importer.py (E1); E3 fornece IDs Pipe e E4 acrescenta a topologia ao cadastro complementar. Pendente: adaptador canônico de cenários/resultados e Tela 2. |
| T01-06 | Implementar DataIntegrationService | Dados e Integração | T01-02 a T01-05 | `src/services/integration_service.py` | Teste integra todas as fontes, gera relatório | **Parcial** | E4: implement/src/services/integration_service.py prepara/importa 168 registros no PostgreSQL. Pendente: orquestração de todas as fontes; classe DataIntegrationService multifonte não implementada. |
| T01-07 | Implementar detecção de conflitos e registros sem vínculo | Dados e Integração | T01-06 | (mesmo arquivo de T01-06) | Teste com dados conflitantes e sem correspondência | **Parcial** | E4: ComplementaryAdapter preserva conflitos, rejeitados e órfãos; test_invalidos_conflitos_e_orfaos_preservados aprovado. Pendente: cobertura multifonte e auditoria manual completa. |
| T01-08 | Implementar normalização de unidades e datas | Dados e Integração | T01-06 | `src/services/normalization.py` | Teste converte unidades conforme padrão | **Parcial** | Na main: unidades de séries Net3 normalizadas (E1); E4: datas UTC e diâmetro/extensão da topologia no DTO auxiliar. Pendente: normalização genérica GIS/SCADA/manutenção; normalization.py genérico ausente. |
| T01-09 | Implementar DataStore in-memory | Dados e Integração | T01-01 | `src/persistence/data_store.py` | Teste armazena e recupera entidades por ID | **Concluída** | Na main: implement/src/persistence/data_store.py e test_data_store.py (E2), armazenamento/recuperação e isolamento verificados. Não substitui PostgreSQL operacional. |
| T01-10 | Teste de integração completo com todos os mocks | Validação | T01-06 a T01-09 | `tests/test_integration.py` | Todas as fontes carregadas, contagens corretas, conflitos detectados | **Parcial** | E4: test_mock_integration.py, PostgreSQL real e AppTest; 9 testes novos/59 totais sem ignorados. Pendente: todas as fontes/mocks previstos originalmente; test_integration.py multifonte não implementado. |

## Diagrama de dependências para conclusão integral (não indica execução)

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
