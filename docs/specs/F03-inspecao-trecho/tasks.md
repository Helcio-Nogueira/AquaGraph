# F03 — Tarefas: Inspecionar Trecho e Leituras

## Estado verificado em 2026-11-07

**1 concluída no recorte, 4 parciais, 2 pendentes. F03 completa não está concluída.**
Os IDs, condições integrais e caminhos planejados foram preservados. A coluna
de cobertura identifica as funções/arquivos realmente existentes, sem declarar
PipeInspector/get_pipe_detail/hydraulic_data nominais implementados quando a
fatia usa app.py e pipe_detail sobre DTO auxiliar.

**E4** refere-se à integração aprovada ec52038, originada na branch
feature/f01-integracao-mocks-postgresql-ui, incorporada à main. São 9 testes
novos em test_mock_integration.py e 59 na suíte PostgreSQL/AppTest completa,
zero ignorados; evidência em integration-mocks-postgres-validation.json e
relatório implement/reports/integration-mocks-postgresql.md nesse commit.
Preservação de valores/qualidade no DataStore já existe na main, mas não é teste
de timeline SCADA, motor de frescor ou inspeção visual no navegador.
A Tela 1 (6d5f040) acrescenta evidência de 65 testes aprovados sem ignorados.

O recorte de T03-01/02/03/05 está descrito em contracts/integracao-mocks.md na
feature e no plano F01 atualizado daquele commit; não conclui o cenário completo
de CA-002/003. Consulte [testing.md](../../testing.md),
[validacao.md](../../validacao.md) e o [quadro F01](../F01-integracao-dados/tasks.md).

## Quadro de Tarefas

| ID | Tarefa | Responsável | Dependência | Arquivos previstos originalmente | Condição de conclusão integral | Estado | Cobertura existente / pendência |
|---|---|---|---|---|---|---|---|
| T03-01 | Implementar `NetworkQueryService.get_pipe_detail()` | Dados e Integração | F01 | `src/services/network_query.py` | Teste retorna detalhes completos do trecho com nós | **Parcial** | E4: implement/src/services/network_query.py fornece pipe_detail(snapshot, pipe_id), cadastro/histórico e endpoints. Pendente: contrato canônico completo; get_pipe_detail() nominal ausente; não forçar geometria fictícia. |
| T03-02 | Implementar assembly de dados hidráulicos (pressão nos nós, vazão no trecho) | Dados e Integração | T03-01 | `src/services/hydraulic_data.py` | Teste: pressão nos nós, vazão no trecho retornados com origem e atualidade corretos | **Parcial** | E4: pipe_detail associa pressão nodal e vazão/velocidade da ligação à amostra liberada; UI mostra origem simulado e instante. Pendente: assembly canônico com atualidade/leituras de sensores; hydraulic_data.py nominal ausente. |
| T03-03 | Implementar componente PipeInspector | Interface | T03-01, DEC-005 | `src/ui/pipe_inspector.*` | Painel exibe cadastro com campos desconhecidos marcados como "Desconhecido" | **Parcial** | E4: implement/src/ui/app.py apresenta cadastro, desconhecidos, topologia, hidráulica e histórico mock. Pendente: PipeInspector completo, componentes de leitura/frescor e inspeção visual no navegador. |
| T03-04 | Implementar timeline de leituras | Interface | T03-01, DEC-005 | `src/ui/reading_timeline.*` | Gráfico com origem e atualidade de cada ponto | **Pendente** | Timeline SCADA e reading_timeline não implementadas; lista de eventos/intervenções e amostra hidráulica não são gráfico de leituras. |
| T03-05 | Teste: trecho com cadastro incompleto | Validação | T03-03 | `tests/test_pipe_incomplete.py` | CA-002 verificado — campos ausentes exibem "Desconhecido" | **Parcial** | E4: test_streamlit_real_desconhecidos_historico_e_rerun_sem_avancar verifica Desconhecido, histórico e rerun sem avanço do cursor. Pendente: todos os passos/rótulos de CA-002 e inspeção visual; test_pipe_incomplete.py nominal ausente. |
| T03-06 | Teste: leitura desatualizada | Validação | T03-04 | `tests/test_reading_stale.py` | CA-003 verificado — marcação visual distinta com valor e origem preservados | **Pendente** | Teste específico CA-003/leitura desatualizada na UI não implementado. Preservação de dimensões no DataStore não comprova cálculo de frescor ou marcação visual. |
| T03-07 | Navegação ficha → detalhe → mapa no mesmo snapshot — implementada no recorte Net3 | Interface/Validação | T03-01/02/03, T02-08 | `implement/src/ui/app.py`, `implement/tests/test_mock_integration.py` | “Ver mais opções” mantém pipe_id, replay, dataset, sample_index e simulated_at; cadastro/modelo/hidráulica/histórico/inventário reaproveitados; retorno preserva destaque; leitura ausente não vira zero; teste AppTest local, sem inspeção visual de navegador | **Concluída no recorte** | AppTest local; inspeção física no navegador pendente. |

Atualização 2026-11-10 (branch `feature/ui-explicacoes-visual`, DEC-028 provisória): a
ficha rápida ganhou "Evolução nas amostras liberadas" (vazão do trecho e pressões das
pontas nas últimas 24 amostras, `pipe_history`). É série simulada, não leitura de sensor
com origem e atualidade por ponto: T03-04 e T03-06 continuam pendentes.

T03-01/02/03/05 possuem cobertura parcial por pipe_detail/app.py e AppTest.
T03-04/06 (timeline e frescor SCADA) seguem pendentes; os componentes genéricos
nominais da tabela original não são declarados concluídos. T03-07 não implementa
a entrada/cálculo da Tela 2, especificada em F05/T05-08–12.


## Diagrama de dependências para conclusão integral (não indica execução)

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
