# F03 — Tarefas: Inspecionar Trecho e Leituras

> **Caminhos relativos a `implement/` (DEC-024).** `src/…` = `implement/src/…` e `tests/…` = `implement/tests/…`; os componentes de UI citados como `src/ui/<componente>.*` ficam em `implement/src/ui/components/<componente>.py`; `contracts/` e `mocks/` continuam na raiz do repositório (`docs/plano/02-arquitetura.md` §2.2.6).

## Quadro de Tarefas

| ID | Tarefa | Responsável | Dependência | Arquivos Esperados | Evidência de Conclusão |
|---|---|---|---|---|---|
| T03-01 | Implementar `NetworkQueryService.get_pipe_detail()` | Dados e Integração | F01 | `src/services/network_query.py` | Teste retorna detalhes completos do trecho com nós |
| T03-02 | Implementar assembly de dados hidráulicos (pressão nos nós, vazão no trecho) | Dados e Integração | T03-01 | `src/services/hydraulic_data.py` | Teste: pressão nos nós, vazão no trecho retornados com origem e atualidade corretos |
| T03-03 | Implementar componente PipeInspector | Interface | T03-01, DEC-005 | `src/ui/pipe_inspector.*` | Painel exibe cadastro com campos desconhecidos marcados como "Desconhecido" |
| T03-04 | Implementar timeline de leituras | Interface | T03-01, DEC-005 | `src/ui/reading_timeline.*` | Gráfico com origem e atualidade de cada ponto |
| T03-05 | Teste: trecho com cadastro incompleto | Validação | T03-03 | `tests/test_pipe_incomplete.py` | CA-002 verificado — campos ausentes exibem "Desconhecido" |
| T03-06 | Teste: leitura desatualizada | Validação | T03-04 | `tests/test_reading_stale.py` | CA-003 verificado — marcação visual distinta com valor e origem preservados |

## Diagrama de Dependências

```mermaid
flowchart TD
    F01["F01: Dados carregados"]
    DEC005["DEC-005: Framework de interface"]
    T03_01["T03-01: get_pipe_detail()"]
    T03_02["T03-02: Assembly de dados hidráulicos"]
    T03_03["T03-03: PipeInspector"]
    T03_04["T03-04: Timeline de leituras"]
    T03_05["T03-05: Teste cadastro incompleto"]
    T03_06["T03-06: Teste leitura desatualizada"]

    F01 --> T03_01
    T03_01 --> T03_02
    T03_01 --> T03_03
    T03_01 --> T03_04
    DEC005 --> T03_03
    DEC005 --> T03_04
    T03_03 --> T03_05
    T03_04 --> T03_06
```
