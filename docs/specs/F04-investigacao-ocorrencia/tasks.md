# F04 — Tarefas: Investigar Ocorrência

## Quadro de Tarefas

| ID | Tarefa | Responsável | Dependência | Arquivos Esperados | Evidência de Conclusão |
|---|---|---|---|---|---|
| T04-01 | Implementar `NetworkQueryService.get_occurrence_detail()` | Dados e Integração | F01 | `src/services/network_query.py` | Teste retorna ocorrência com evidências e hipóteses |
| T04-02 | Implementar componente OccurrenceInvestigator | Interface | T04-01, DEC-005 | `src/ui/occurrence_investigator.*` | Painel exibe evidências, hipóteses e recomendações |
| T04-03 | **Parcial (recorte descritivo, DEC-023)** — destaque de trechos candidatos no mapa | Interface | T04-02, T02-04 | `src/ui/schematic_map.py`, `src/services/attention_service.py` | Trechos adjacentes ao ponto de atenção descritivo destacados em laranja na Tela 1 (`test_attention_service.py`, AppTest `test_cabecalho_kpis_e_ponto_de_atencao_nivel_b_sem_avancar`); sem ocorrência T04-01/T04-02 nem detector F10. Em 2026-11-10 (branch `feature/ui-explicacoes-visual`, DEC-029 provisória): a avaliação agendada grava os trechos candidatos por amostra, e o bloco "Área de busca" ao lado do mapa mostra um botão "Inspecionar trecho X" por candidato (`test_area_de_busca_usa_a_avaliacao_gravada_sem_recalcular`) |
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
