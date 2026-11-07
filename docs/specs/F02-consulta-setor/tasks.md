# F02 — Tarefas: Consultar Rede por Setor

## Quadro de Tarefas

| ID | Tarefa | Responsável | Dependência | Arquivos Esperados | Evidência de Conclusão |
|---|---|---|---|---|---|
| T02-01 | Implementar `NetworkQueryService.get_sectors()` | Dados e Integração | F01 completa | `src/services/network_query.py` | Teste retorna lista de setores com contadores corretos |
| T02-02 | Implementar `NetworkQueryService.get_sector_detail()` | Dados e Integração | T02-01 | `src/services/network_query.py` | Teste retorna dados filtrados por setor |
| T02-03 | Implementar derivação de alertas (sensores sem comunicação, leituras desatualizadas) | Dados e Integração | T02-02 | `src/services/alert_service.py` | Teste detecta sensor sem comunicação e leitura desatualizada |
| T02-04 | Implementar componente MapViewer | Interface | T02-02, DEC-005 | `src/ui/map_viewer.*` | Mapa exibe trechos e sensores do setor selecionado |
| T02-05 | Implementar componente SectorDashboard | Interface | T02-02, DEC-005 | `src/ui/sector_dashboard.*` | Painel exibe indicadores sincronizados com setor |
| T02-06 | Implementar sincronização de seleção de setor | Interface | T02-04, T02-05 | `src/ui/sector_sync.*` | Teste: trocar setor atualiza mapa + dashboard + alertas |
| T02-07 | Teste de integração: troca de setor end-to-end | Validação | T02-06 | `tests/test_sector_switch.py` | CA-001 verificado |
| T02-08 | Mapa esquemático e ficha rápida selecionáveis — implementado no recorte Net3 | Interface/Dados | PND-019, DEC-022 | `implement/src/ui/schematic_map.py`, `implement/src/ui/app.py`, `implement/src/adapters/net3_inventory.py` | 117 Pipes selecionáveis; traçado preserva vértices; uma seleção mapa/lista, destaque e ficha coerentes; ausência de leitura explícita; sem fundo cartográfico |
| T02-09 | Validar seleção e snapshot compartilhado — validação local AppTest | Validação | T02-08 | `implement/tests/test_schematic_map.py`, `implement/tests/test_mock_integration.py` | Duas seleções, mapa/lista equivalentes, mesma amostra durante navegação/avanço do worker; atualização só consulta; fixture incompleto mantém geometria/seleção; eventos do mapa simulados pelo protocolo Plotly, sem alegar clique de navegador |

T02-08/09 delimitam a fatia implementada. T02-04 tem cobertura parcial por mapa
esquemático; mapa cartográfico e camadas/alertas/sensores completos permanecem
pendentes. T02-07/CA-001 completo não é considerado aprovado por esses testes.
Inspeção no navegador não foi realizada (host de acesso indisponível).

## Diagrama de Dependências

```mermaid
flowchart TD
    F01["F01: Dados carregados"]
    DEC005["DEC-005: Framework de interface"]
    T02_01["T02-01: get_sectors()"]
    T02_02["T02-02: get_sector_detail()"]
    T02_03["T02-03: Derivação de alertas"]
    T02_04["T02-04: MapViewer"]
    T02_05["T02-05: SectorDashboard"]
    T02_06["T02-06: Sincronização de setor"]
    T02_07["T02-07: Teste de integração"]

    F01 --> T02_01
    T02_01 --> T02_02
    T02_02 --> T02_03
    T02_02 --> T02_04
    T02_02 --> T02_05
    DEC005 --> T02_04
    DEC005 --> T02_05
    T02_04 --> T02_06
    T02_05 --> T02_06
    T02_06 --> T02_07
```
