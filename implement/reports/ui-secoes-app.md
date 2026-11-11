# UI em seções de aplicativo (DEC-031) — relatório

Branch `feature/ui-secoes-app` (base `feature/ui-direcao-a` @1eb0213). Data: 2026-11-10.

## O que mudou

- **Menu lateral** (`st.navigation`) com logotipo, três seções e um rodapé com o estado da reprodução: 1) Centro Operacional, que é a Tela 1 e a Tela 2 de antes e abre por padrão; 2) Instalar sensores; 3) Envio de equipes. Os widgets da seção 1 usam `persist_state="session"` para não perder a escolha ao trocar de seção.
- **Seção 2** (`services/sensor_placement.py`, `ui/sensor_siting.py`): até 8 hipóteses de vazamento de 10 L/s em 6 h. Os trechos vêm da área de busca da avaliação agendada (até 4) e depois do ranking F07. Cada ponto da rede (92 junções e 117 tubulações) é avaliado pela regra de detecção da F06, com os limiares da DEC-030. A tela mostra o ranking por cobertura, o mapa dos 10 melhores pontos, uma tabela curta e as limitações. O cálculo roda só ao clicar em "Calcular" e o resultado fica na sessão, por amostra.
- **Seção 3** (`services/dispatch_service.py`, `ui/dispatch_panel.py`): duas listas separadas. "Agora" vem da avaliação gravada e gera uma ordem de verificação na área de busca quando o nível é atenção ou acionar. "Planejado" mostra o top 5 do F07 com uma ação curta. A seção também tem um mapa dos destinos e o botão "Ver no Centro Operacional", que seleciona o trecho e volta à seção 1. Não mostra equipes nem tempos.
- **Layout** (pedido "sem espaços gigantes em branco"): a evolução do trecho foi para baixo do mapa e o aviso de "Resultado pendente" da Tela 2 foi para a coluna da revisão. Na seção 3 os cartões ficaram compactos e o mapa passou a 640 px; na seção 2 as hipóteses viraram pílulas. O menu tem 244 px e as margens laterais são menores.

## Tempos reais do cálculo da seção 2

| Medição | Hipóteses | Tempo |
|---|---|---|
| `test_sensor_placement` (WNTR real, amostra 5) | 2 | 0,60 s e 1,15 s (0,29–0,70 s cada) |
| `test_secoes_app` (AppTest, amostra 5), 4 execuções | 8 | 4,04 s · 4,23 s · 4,07 s · 4,76 s (0,41–0,96 s cada) |
| Navegador, clique até o mapa aparecer (inclui renderização; amostras 67–126 da demo ao vivo) | 8 | 6,9 s · 7,5 s · 8,6 s · 11,6 s · 15,3 s |

O tempo cresce com a amostra (cada execução pareada simula desde t = 0) e com a carga da máquina, que também rodava a demo ao vivo.

## Diferença de altura entre colunas (1440 × 900, Chrome headless)

A medida é a base do último elemento visível de cada coluna menos o topo da linha, ignorando expanders fechados. O "antes" é o commit `3fdda7c`, rodado de uma cópia `git archive` no scratchpad.

| Tela | Antes (esq. / dir.) | Diferença | Depois (esq. / dir.) | Diferença |
|---|---|---|---|---|
| Seção 1 · linha do mapa | 880 / 1798 | 918 px | 1254 / 1298 | 44 px |
| Seção 2 · mapa / tabela | 610 / 853 | 243 px | 610 / 614 | 4 px |
| Seção 3 · listas / mapa | 1966 / 744 | 1222 px | 886 / 814 | 72 px |
| Tela 2 · formulário / revisão | 418 / 290 | 128 px | 397 / 389 | 8 px |

Na seção 3 a altura depende do nível gravado: com uma ordem "Agora", a coluna da esquerda cresce cerca de 100 px.

Nas três seções e na Tela 2 não houve rolagem horizontal (`scrollWidth ≤ clientWidth`), nenhuma exceção e nenhum erro. "Ver no Centro Operacional" voltou para `/` com o trecho 101 na ficha.

Capturas: `C:\Users\lucas\AppData\Local\Temp\claude\C--Users-lucas-OneDrive--rea-de-Trabalho-aquagraphfinal\eb38f12a-c59c-45be-873f-3e7114e1289c\scratchpad\secoes\` (`secao1|secao2|secao3|tela2-antes|depois[-dobra].png`).

## Testes executados (focados; a suíte completa não foi rodada)

Comando na raiz: `$env:PYTHONPATH="implement;implement/tests"; $env:AQUAGRAPH_POSTGRES_TESTS="1"; .\.venv\Scripts\python.exe -B -m unittest <módulo>`

| Módulo | Resultado |
|---|---|
| test_sensor_placement | 10 OK |
| test_dispatch_service | 10 OK |
| test_secoes_app | 3 OK (AppTest com PostgreSQL + rodapé) |
| test_tela1_ao_vivo_ui | 22 OK (só a ordem da 1ª dobra foi atualizada: a evolução vem logo após o mapa) |
| test_mock_integration | 18 OK |
| test_ui_explicacoes | 5 OK |
| test_scenario_from_monitoring | 13 OK |
| test_sensor_planner_app | 2 OK (afetado pela posição do aviso pendente) |

## Limitações

- A seção 2 faz um ranking ponto a ponto, não uma otimização combinatória. As hipóteses são só de vazamento e escolhidas por regra declarada; os dados são sintéticos (Net3) e o limiar do instrumento é assumido. Nesta rede quase todos os melhores pontos são de vazão: com 10 L/s, a queda de pressão raramente passa de 0,5 mca.
- As seções 2 e 3 não acompanham ao vivo: usam a amostra exibida na sessão e a atualização acontece no Centro Operacional.
- O rótulo do menu da seção 2 é "Instalar sensores", porque "Onde instalar sensores" é cortado a 244 px; o título da página mantém o nome completo.
- Sem cadastro de equipes, a seção 3 não indica quem vai nem quanto tempo leva.
