# F04 — Tarefas: Investigar Ocorrência

> **Caminhos relativos a `implement/` (DEC-024).** `src/…` = `implement/src/…` e `tests/…` = `implement/tests/…`; os componentes de UI citados como `src/ui/<componente>.*` ficam em `implement/src/ui/components/<componente>.py`; `contracts/` e `mocks/` continuam na raiz do repositório (`docs/plano/02-arquitetura.md` §2.2.6).

## Quadro de Tarefas

| ID | Tarefa | Responsável | Dependência | Arquivos Esperados | Evidência de Conclusão |
|---|---|---|---|---|---|
| T04-01 | Implementar `NetworkQueryService.get_occurrence_detail()` | Dados e Integração | F01 | `src/services/network_query.py` | Teste retorna ocorrência com evidências e hipóteses |
| T04-02 | Implementar componente OccurrenceInvestigator | Interface | T04-01, DEC-005 | `src/ui/occurrence_investigator.*` | Painel exibe evidências, hipóteses e recomendações |
| T04-03 | Implementar destaque de trechos candidatos no mapa | Interface | T04-02, T02-04 | `src/ui/map_viewer.*` (extensão) | Trechos candidatos visualmente destacados no mapa |
| T04-04 | Implementar navegação "Investigar no simulador" | Interface | T04-02, F05 | `src/ui/navigation.*` | Clicar abre Tela 2 com contexto da ocorrência |
| T04-05 | Mock: ocorrência com hipóteses indistinguíveis | Dados e Integração | T04-01 | `mocks/ocorrencias/` | Dados mock com cenários indistinguíveis criados |
| T04-06 | Teste: hipóteses indistinguíveis (CA-007) | Validação | T04-02, T04-05 | `tests/test_indistinguishable.py` | CA-007 verificado — sistema indica hipóteses indistinguíveis |

## Diagrama de Dependências

```mermaid
flowchart TD
    F01["F01: Dados carregados"]
    F05["F05: Simulador"]
    DEC005["DEC-005: Framework de interface"]
    T02_04["T02-04: MapViewer"]
    T04_01["T04-01: get_occurrence_detail()"]
    T04_02["T04-02: OccurrenceInvestigator"]
    T04_03["T04-03: Destaque de trechos no mapa"]
    T04_04["T04-04: Navegação para simulador"]
    T04_05["T04-05: Mock hipóteses indistinguíveis"]
    T04_06["T04-06: Teste CA-007"]

    F01 --> T04_01
    T04_01 --> T04_02
    T04_01 --> T04_05
    DEC005 --> T04_02
    T04_02 --> T04_03
    T02_04 --> T04_03
    T04_02 --> T04_04
    F05 --> T04_04
    T04_02 --> T04_06
    T04_05 --> T04_06
```
