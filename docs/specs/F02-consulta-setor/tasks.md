# F02 — Tarefas: Consultar Rede por Setor

## Estado verificado em 2026-11-07

**2 concluídas no recorte, 4 parciais, 3 pendentes. F02 completa não está concluída.**
Parcial registra cobertura funcional limitada, não a existência do método ou
componente nominal planejado. Os arquivos previstos e as condições integrais
abaixo permanecem como referência; não são funcionalidades automaticamente
entregues por existir uma UI complementar.

**E4** refere-se à integração aprovada ec52038, originada na branch
feature/f01-integracao-mocks-postgresql-ui, incorporada à main. Nela,
implement/src/services/network_query.py oferece replays/datasets/snapshot e
implement/src/ui/app.py consulta cadastro/hidráulica/histórico: 59 testes
PostgreSQL/AppTest aprovados, zero ignorados, registrados no manifesto e no
relatório integration-mocks-postgresql.md. A Tela 1 (6d5f040) acrescenta evidência de 65 testes aprovados sem ignorados.

A DEC-016 define apenas o contexto único Net3. Troca entre setores Alpha/Beta
não é critério de conclusão; ainda falta a sincronização completa desse contexto
entre mapa, sensores, alertas e ocorrências. As dependências abaixo continuam
referentes ao escopo integral. Consulte [testing.md](../../testing.md),
[validacao.md](../../validacao.md) e o [quadro F01](../F01-integracao-dados/tasks.md).

## Quadro de Tarefas

| ID | Tarefa | Responsável | Dependência | Arquivos previstos originalmente | Condição de conclusão integral | Estado | Cobertura existente / pendência |
|---|---|---|---|---|---|---|---|
| T02-01 | Implementar `NetworkQueryService.get_sectors()` | Dados e Integração | F01 completa | `src/services/network_query.py` | Teste retorna lista de setores com contadores corretos | **Parcial** | E4: UI identifica setor único net3; serviço consulta replays/datasets/snapshot. Pendente: get_sectors() e seus contadores de sensores/alertas/ocorrências; método nominal não implementado. |
| T02-02 | Implementar `NetworkQueryService.get_sector_detail()` | Dados e Integração | T02-01 | `src/services/network_query.py` | Teste retorna dados filtrados por setor | **Parcial** | E4: NetworkQueryService.snapshot retorna cadastro complementar e hidráulica liberada. Pendente: get_sector_detail(), ocorrências/alertas/sensores completos e contexto geográfico. |
| T02-03 | Implementar derivação de alertas (sensores sem comunicação, leituras desatualizadas) | Dados e Integração | T02-02 | `src/services/alert_service.py` | Teste detecta sensor sem comunicação e leitura desatualizada | **Pendente** | AlertService e derivação de comunicação/frescor não implementados. Inventário acústico desativado não comprova alertas SCADA. |
| T02-04 | Implementar componente MapViewer | Interface | T02-02, DEC-005 | `src/ui/map_viewer.*` | Mapa exibe trechos e sensores do setor selecionado | **Parcial** | Mapa esquemático Net3 implementado em schematic_map.py, com seleção e lista alternativa. Camadas completas de sensores/alertas e mapa cartográfico com CRS validado seguem pendentes. |
| T02-05 | Implementar componente SectorDashboard | Interface | T02-02, DEC-005 | `src/ui/sector_dashboard.*` | Painel exibe indicadores sincronizados com setor | **Parcial** | E4: implement/src/ui/app.py mostra número de tubulações com cadastro visível, origem e instante liberado. Pendente: dashboard completo de sensores, alertas e ocorrências; SectorDashboard nominal ausente. |
| T02-06 | Implementar sincronização de seleção de setor | Interface | T02-04, T02-05 | `src/ui/sector_sync.*` | Teste: trocar setor atualiza mapa + dashboard + alertas | **Pendente** | Net3 é contexto único (DEC-016), mas sincronização completa de mapa, dashboard e alertas não implementada. Seleção de replay/dataset não equivale à seleção/sincronização de setor. |
| T02-07 | Teste de integração: troca de setor end-to-end | Validação | T02-06 | `tests/test_sector_switch.py` | CA-001 verificado | **Pendente** | AppTest de E4 cobre consulta complementar, não E2E completo de CA-001. Validar contexto único Net3, sem alternância Alpha/Beta; camadas/alertas completos ainda ausentes. | **Concluída no recorte** | AppTest local; inspeção física no navegador pendente. |
| T02-08 | Mapa esquemático e ficha rápida selecionáveis — implementado no recorte Net3 | Interface/Dados | PND-019, DEC-022 | `implement/src/ui/schematic_map.py`, `implement/src/ui/app.py`, `implement/src/adapters/net3_inventory.py` | 117 Pipes selecionáveis; traçado preserva vértices; uma seleção mapa/lista, destaque e ficha coerentes; ausência de leitura explícita; sem fundo cartográfico | **Concluída no recorte** | AppTest local; inspeção física no navegador pendente. |
| T02-09 | Validar seleção e snapshot compartilhado — validação local AppTest | Validação | T02-08 | `implement/tests/test_schematic_map.py`, `implement/tests/test_mock_integration.py` | Duas seleções, mapa/lista equivalentes, mesma amostra durante navegação/avanço do worker; atualização só consulta; fixture incompleto mantém geometria/seleção; eventos do mapa simulados pelo protocolo Plotly, sem alegar clique de navegador | **Concluída no recorte** | AppTest local; inspeção física no navegador pendente. |

Atualização 2026-11-10 (branch `feature/ui-explicacoes-visual`, DEC-028/029 provisórias):
a Tela 1 acompanha a reprodução ao vivo e mostra o nível da avaliação agendada no
cabeçalho e na faixa "Situações mais críticas" (`test_tela1_ao_vivo_ui.py`). Isso amplia
T02-05 (indicadores) e T02-08/09 (mesmo snapshot, agora seguindo o cursor com a chave
ligada), sem mudar os estados abaixo. O nível agendado não é alerta de sensor: T02-03 e
CA-004 continuam pendentes.

T02-08/09 delimitam a fatia implementada. T02-04 tem cobertura parcial por mapa
esquemático; mapa cartográfico e camadas/alertas/sensores completos permanecem
pendentes. T02-07/CA-001 completo não é considerado aprovado por esses testes.
Inspeção no navegador não foi realizada (host de acesso indisponível).


## Diagrama de dependências para conclusão integral (não indica execução)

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
