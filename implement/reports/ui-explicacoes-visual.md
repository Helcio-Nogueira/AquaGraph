# Entrega — explicações na tela, revisão visual e revisão de código

Data: 2026-11-10. Branch `feature/ui-explicacoes-visual` (worktree `wt/ui-explicacoes-visual`),
base `4334b24` (Tela 1 ao vivo + F06 sensores virtuais integradas). Plano:
`docs/plano-feedback-po-2026-11-10.md`, seção 3.3 (TUI-01 a TUI-04).

## TUI-01 — explicações

**Problema (P8).** No percurso narrado de 10/11/2026, a equipe que vai apresentar não
entendeu a camada de prioridade preventiva, o horizonte comparado, as maiores variações
de pressão e vazão, as curvas no horizonte e o mca. A interface precisa se explicar.

**O que mudou.** Só textos de apresentação; comportamento, layout geral, cores e chaves de
sessão ficaram como estavam.

- `src/ui/help_texts.py` (novo) centraliza todos os textos de ajuda das duas telas.
  Limiares e valores citados são lidos das constantes dos serviços no momento da chamada
  (`risk_monitor.ATTENTION_MCA/TEAM_MCA`, `attention_service.DISPLAY_THRESHOLD_MCA`,
  `priority_service.WEIGHTS/CATEGORIES/CONSERVATIVE/UNCERTAINTY_STEP`,
  `scenario_service.MODEL_DURATION_S` e tolerâncias, `scenario_runner.MAX_HORIZON_H/STEP_S/MAX_LEAK_LS`,
  `scenario_diff.SIGNIFICANT_*`, `sensor_evaluation.DEFAULT_*_THRESHOLD_*`, ganho e cortes).
  Sem constante no código, só a velocidade de 30 ou 60 s por hora simulada (DEC-028) e o
  horizonte de 12 meses do F07 (DEC-025), citados com a decisão de origem.
- **Topo das duas telas:** "Como ler esta tela" (para que serve, fluxo em 5 passos, o que é
  sintético/mock/simulado e o que não é) e "Glossário" (24 termos), expanders fechados.
- **Ponto de uso:** `help=` em métricas, controles e cabeçalhos de tabela
  (`st.column_config.Column(help=…)`, sem mudar formato) e legendas curtas `st.caption`
  junto do elemento. Um único "O que significa?" em expander, para o texto longo do F07.
- Textos que os testes existentes usam como evidência de comportamento (por exemplo
  "não é vazamento confirmado", "Resultado Pendente de Execução", "Acionar equipe técnica"
  no markdown) não foram repetidos nas ajudas, para não tornar essas verificações vazias.

### Termos explicados e onde

| Termo / elemento | Onde |
|---|---|
| Para que serve a tela, fluxo, sintético/mock/simulado, o que não é (anomalia ≠ vazamento, índice F07 ≠ probabilidade, cenário não altera a Tela 1, sensor virtual não altera a rede) | "Como ler esta tela", topo da Tela 1 e da Tela 2 |
| mca, L/s, m/s, ΔP, ΔQ, Net3, EPANET/WNTR, junção/nó, trecho/ligação, reprodução (replay)/amostra liberada, snapshot, mock, avaliação agendada, heurística, F07, incerteza cadastral, imputação conservadora, fila RF experimental, referência × alternativa, horizonte, demand-driven, sensor virtual, H1 × H2, limiar do instrumento | "Glossário", topo das duas telas |
| Total de tubulações, extensão, instante simulado, amostra liberada | `help=` nas métricas do topo da Tela 1 |
| Reprodução, dataset complementar, Atualizar consulta | `help=` em "Opções técnicas da demonstração" |
| Acompanhar ao vivo e velocidade (~2 s de consulta; 1 h simulada a cada 30 ou 60 s) | `help=` da chave "Acompanhar ao vivo" |
| Avaliação agendada e níveis monitorar / atenção do operador / acionar equipe técnica (10 e 20 mca) | legenda sob "Situações mais críticas · avaliação agendada" |
| Prioridade de ocorrência × prioridade preventiva | legendas nas duas colunas do painel agendado |
| Ponto de atenção (queda ≥ 1 mca, 2 amostras) e níveis A/B/C | legenda após o banner e os níveis, nos três estados |
| Camada de prioridade preventiva (F07) e cores do mapa | `help=` da chave da camada e legenda do mapa |
| Ficha rápida: vazão (L/s, sinal = sentido), velocidade (m/s), pressão (mca, 10 mca ≈ 1 bar) | legenda da ficha; `help=` em "Ver mais opções" e "Simular intervenção" |
| Evolução do trecho (linhas e eixos) | legenda sob o gráfico |
| Ranking F07: índice, categoria, incerteza cadastral, fatores ausentes, imputação conservadora, horizonte | legenda do painel, `help=` nas 4 métricas, na chave e no seletor; "O que significa? · índice, categoria e incerteza do F07"; `help` nos cabeçalhos da tabela e da tabela de fatores |
| Fila RF experimental (escore, atenção por ausência, corte, K) | legenda da fila, `help=` do K e dos cabeçalhos |
| Origem fixada e por que fica congelada | legenda e `help=` nas 4 métricas da origem |
| Tipo de intervenção, bomba, estado, vazão do vazamento | `help=` nos controles |
| Horizonte comparado (0–24 h, passo 1 h, limite de 168 h do modelo) | `help=` do controle e legenda logo abaixo |
| Revisão da hipótese | legenda sob o cartão |
| Verificações de reprodução (0,001) e pré-origem (0,01) | legenda sob as verificações |
| Referência × alternativa | legenda sob os cartões |
| Instante comparado | `help=` do controle |
| ΔQ no trecho, maior queda/elevação ΔP, nós e ligações alteradas (0,1) | `help=` nas 5 métricas e legenda "ΔP = P alt − P ref…" |
| Pressão negativa / demand-driven | legenda após o aviso |
| Mapa de ΔP (cores, tamanho, escala, trecho dourado) | legenda sob o mapa |
| Maiores variações de pressão e de vazão (P ref, P alt, ΔP; Q ref, Q alt, ΔQ; sinal negativo) | legendas sob as tabelas e `help` nos cabeçalhos |
| Curvas no horizonte (linhas e eixos) | legenda sob o gráfico |
| Elementos exclusivos da alternativa | legenda ampliada |
| Sensores virtuais: hipóteses H1 × H2, vazão, outro trecho, sensores de pressão/vazão, limiar do instrumento | `help=` nos controles; legenda sob a revisão |
| Ganho, sem ganho, prioridade, \|Δ\| máx. | legenda sob "Avaliação por sensor", `help=` da métrica "Sem ganho" e dos cabeçalhos |
| Sugestões ponto a ponto; curvas H1 × H2 | legenda das sugestões; `help=` do seletor de curvas |

### Testes

`tests/test_ui_explicacoes.py` (novo): conteúdo do glossário e do "Como ler"; limiares
seguem as constantes dos serviços (com `patch`); AppTest do topo das duas telas, sem
banco; e, com PostgreSQL (opt-in), um percurso Tela 1 → Tela 2 com simulação executada →
sensores virtuais, verificando legendas e `help=` nos elementos reais e que o relógio da
reprodução não muda.

Execuções em 10/11/2026, PowerShell na raiz da worktree, PostgreSQL de desenvolvimento
compartilhado (`AQUAGRAPH_POSTGRES_TESTS=1`):

- `test_ui_explicacoes` sem banco: `Ran 5 tests in 2.814s — OK (skipped=1)`; com banco:
  `Ran 5 tests in 24.932s — OK`.
- Afetados (`test_mock_integration`, `test_scenario_from_monitoring`,
  `test_tela1_ao_vivo_ui`, `test_sensor_planner_app`, `test_ui_explicacoes`):
  `Ran 48 tests in 327.138s — FAILED (errors=1)`. O erro foi
  `test_mapa_lista_ficha_detalhe_e_retorno_usam_mesmo_trecho`: depois de "Voltar ao
  mapa", a execução terminou sem o seletor `pipe_choice` (`KeyError`). Não foi timeout,
  porque o AppTest levanta `RuntimeError` nesse caso. Nessa linha o teste não confere
  `app.error`, então a causa não ficou registrada; a hipótese é um erro transitório do
  banco compartilhado, capturado pelo `st.error` do `main`. O erro não se repetiu: teste
  isolado `Ran 1 test in 35.739s — OK`; módulo inteiro `Ran 18 tests in 171.003s — OK`.
- Suíte completa, uma vez, sobre `74810ff`:
  `$env:PYTHONPATH="implement"; $env:AQUAGRAPH_POSTGRES_TESTS="1"; .\.venv\Scripts\python.exe -B -m unittest discover -s implement/tests -p "test_*.py"`
  → `Ran 186 tests in 553.836s — OK` (log em `ui-explicacoes-visual-tests.log`).

### Limitações

- As ajudas `help=` aparecem ao passar o mouse no ícone "?". Os termos de P8 também têm
  legenda visível sem interação (camada F07, horizonte comparado, maiores variações,
  curvas no horizonte, mca, ΔP/ΔQ).
- O "Como ler esta tela" e o "Glossário" ocupam uma linha nova no topo das duas telas.
  Posição e estilo ficam para a revisão visual da TUI-02.
- Os rótulos existentes que já trazem números (por exemplo "Nós com |ΔP| ≥ 0,1 mca" e
  "tolerância 0,001" nas verificações) não foram alterados. As ajudas novas leem os
  mesmos valores das constantes.

## TUI-02 — revisão visual (parte A)

Data: 2026-11-10. Base `271b4e3`. Fonte: relatório do revisor de front-end
(`RELATORIO-TUI-02.md`, sobre `4334b24`) e as capturas "antes" na mesma pasta do
scratchpad da sessão (`visual-review\`). Só apresentação: nenhum limiar, regra de risco,
cálculo hidráulico ou campo de contrato mudou; nenhuma dependência nova; nenhum aviso de
dado sintético, mock, heurística ou limitação foi removido.

### Coordenação com a correção ao vivo (parte B)

Outro agente corrige, em `feature/tela1-ao-vivo`, o mecanismo ao vivo da Tela 1. Para não
conflitar, esta parte **não alterou**: a ordem e a estrutura do `main()` da Tela 1 em
`app.py`, as pílulas e os estados do cabeçalho da Tela 1, nem a lógica de
`live_monitor.py` (ali só mudou `history_figure`: cor, traço, altura e `uirevision` das
séries). Atenção no merge: `theme.py` foi reestruturado (tokens + CSS gerado com `var()`).
As regras `.aq-pill*` ficaram com os mesmos valores, agora em tokens; ajustes de CSS da
outra branch precisam ser reaplicados nas regras novas.

### O que foi aplicado

| Item | Onde | O que mudou |
|---|---|---|
| (c) Tokens | `theme.py` | `TOKENS` (neutros, texto, marca/foco, níveis, área de busca, hipótese), `F07`, `F07_BADGE`, `SENSOR_GAIN(_BADGE)`, `DELTA_P`, `SERIES`, `NODES`, `TYPE`, `SPACE`, `RADIUS`, `MIN_FONT_PX`; CSS = `:root{--aq-…}` + regras com `var()` + badges gerados. Regra no docstring: dourado = seleção/intervenção, nunca categoria de dado; vermelho só "Acionar equipe técnica" e erros. Nenhum hex de cor fora de `theme.py` nos módulos da UI. |
| P1.2 | `theme.py`, `app.py`, `maintenance_prioritizer.py`, `scenario_entry.py`, `sensor_planner.py` | `.aq-levels` `auto-fit minmax(220px,1fr)`; `alert()` com tag na linha do título e corpo `min-width:0`; `.aq-section` com wrap e margem 24/8 px; cabeçalho, pílulas e alertas no celular; fileiras de métricas em `st.container(key="aq-kpis*")` → 2 colunas a 390 px (valor e rótulo quebram linha em vez de "…"). |
| P1.3 | `theme.alert(kind=…)` | `alert`/`warn`/`search`/`info`/`neutral`, compatível com `neutral=`. Banner F04 → `search`; "Nenhum sensor selecionado distingue…" → `warn`; detalhe F07 → `warn` com incerteza elevada, senão `neutral`. Nenhum `alert()` vermelho restou fora de erro. |
| P1.4 | `schematic_map.py`, `live_monitor.py`, `help_texts.py`, `sensor_planner.py`, `scenario_entry.py` | Sensores: média `#8ee0c0`, baixa `#7fa38f`, sem ganho com símbolos vazados (`circle-open`/`diamond-open`, linha 2). ΔP: `#ff6b5e → #5a7186 → #4da3ff` e nota "escala relativa ±X mca" no título do mapa (X = o mesmo limite da cor, `delta_scale_bound`). F07: baixa `#6fa8c7`, insignificante `#5a7488`. Anel do ponto de atenção `#ff7a59`. Evolução: pressões `#e9f3fa` pontilhada e `#9fb3c8` tracejada. Traçado base da Tela 2 em ciano a 60 %. Curvas da Tela 2 mantêm ciano/dourado. Legendas em texto (`MAP_LEGEND`, `HISTORY`, `DELTA_MAP`, mapa de sensores) atualizadas. |
| P2.1 | `theme.py`, `app.py` | Rótulo de métrica sem caixa alta (`.8125rem`, 600, `#a9c6d8`: "L/s" e "mca" corretos); valor 1,75rem tabular; `.aq-card-title` 1,25rem; `.aq-risk-level` 1,25rem; rótulos de tile/kicker .75rem; strip 28–44 × 26 px, .6875rem, texto escuro também no cinza e pista "!"/"!!" em atenção/acionar; legendas `#8fb3c9` sem opacidade; ficha rápida com `card_head` ("Trecho X") no lugar do `st.subheader` de 28 px; `st.subheader` restantes em 1,25rem. |
| P2.2 | `theme.py` | `st.info/warning/error` no tema (`stAlertContainer` + `:has(stAlertContent…)`); estilo `.aq-note` e ajudante `theme.note()` criados (não usados ainda: o lugar no topo da Tela 1 é parte B). |
| P2.3 | `app.py`, `scenario_entry.py`, `sensor_planner.py`, `priority_experiment_panel.py`, `theme.number` | Consulta detalhada em pt-BR (2 casas, instantes dd/mm/aaaa); maiores variações e avaliação por sensor com `theme.number/signed`; fila RF com `NumberColumn("%.3f")` (segue numérica e ordenável), métricas, corte, ablação, avaliação temporal e comparação em pt-BR; `theme.number` usa "−" (U+2212) nos negativos. |
| P2.4 | `theme.chart_layout` | Layout Plotly único (fundo, fonte 12/11 px, `hoverlabel`, grades) usado no mapa da Tela 1, mapas de ΔP e sensores, evolução (240 px, legenda `y=-0.22`, `uirevision` por trecho) e curvas da Tela 2 (`tickangle 0` com `nticks 4`: com os 7 propostos, os rótulos se sobrepunham a 390 px); colorbar com fonte 11/12 px. |
| P2.5 (só Tela 2) | `app.render_header` | Sem a pílula "Tela 2 · Simulação…" (repetia o título) e sem a classe `paused` para identificar a tela. |
| P2.6 | `risk_panel.py`, `theme.py` | Top 5 F07 com `CATEGORY_LABEL` ("Crítica") e `.aq-badge.f07-<categoria>`; "acima do corte" RF como `info`; "maior queda" com a classe do nível gravado. |
| P2.7 | `theme.py` | Tags do multiselect `#e9f3fa` sobre `#12304a` com borda ciano; trilho do toggle desligado `#52748a`; bordas de seletor, multiselect e campo numérico `#4f7d98`, voltando à marca no foco. |
| P3 Tela 2 | `scenario_entry.py`, `sensor_planner.py`, `theme.py` | Verificações em linha de chips, com os números em "Detalhe das verificações" (expander) e no `title`; legenda das tolerâncias mantida. `tiles(cols=3)` e acento lateral ciano (referência, H1) / dourado (alternativa, H2). Sugestões S1–S5 como linhas com badge de ganho na cor da classe e botão ao lado; rótulos S1–S5 no mapa com `textposition` alternado. Painel de justificativas `key="aq-transparency"`, 540 px, texto .875rem. Instante de captura da origem formatado. |
| P3 consulta detalhada | `app.render_full_detail`, `priority_experiment_panel.py` | Uma manchete + `theme.section`; duas colunas (cadastro e modelo \| hidráulica e histórico); rótulos legíveis (`ASSET_FIELDS`, `MODEL_FIELDS`) no lugar de snake_case. `st.json` das partições RF virou tabela pequena + legenda "validação operacional: não · calibrado: não". |

### Seletores validados no DOM do Streamlit 1.67

Medidos com Playwright (`dom_probe_a.py`, `dom_probe_c.py` no scratchpad), antes de
escrever as regras:

- Seletor, multiselect e campo numérico usam react-aria, não BaseWeb: a regra antiga
  `[data-baseweb="select"] > div` não casava mais nenhum elemento. Regras novas:
  `[data-testid=stSelectbox|stMultiSelect] .react-aria-ComboBox>[role=group]` e
  `[data-testid=stNumberInputContainer]` (medido depois: `rgb(79,125,152)`).
- Tags do multiselect: `[data-testid=stMultiSelectTagsContainer] [data-tag]` (o fundo
  ciano estava no próprio `span[data-tag]`).
- Trilho do toggle: `label:has(input[role=switch]:not(:checked))>div:first-of-type`
  (medido depois: `rgb(82,116,138)`).
- Não existe mais `stVerticalBlockBorderWrapper`: a borda de `st.container(border=True)`
  fica no próprio `stVerticalBlock`, que recebe a classe `st-key-<chave>`. Por isso os
  cartões ganharam chaves `aq-card-*` (fundo `#0b2030`, borda `#15344a`, raio 12 px).
- Métricas em 2 colunas: `[class*="st-key-aq-kpis"] [data-testid=stColumn]` → 2 × 171 px
  a 390 px, `scrollWidth` 390 (sem rolagem horizontal).
- Alertas: `stAlertContainer` com `stAlertContentInfo|Warning|Error` como filho
  (medido depois: info `#0b2030` com borda esquerda ciano 4 px e texto `#cfe6f3`).

### Contraste antes e depois (pares do item (d) que mudaram)

Recalculado com `visual-review\contrast.py` (WCAG 2.x; ΔE2000; deuteranopia de Machado).
"Antes" do relatório do revisor, ou recalculado com as cores do 1.67 quando indicado.

| Par | Antes | Depois |
|---|---|---|
| `st.caption` sobre o fundo `#071522` | `#8f9aa4` (opacidade .6), 6,43 | `#8fb3c9`, **8,30** |
| `st.caption` sobre o cartão `#0b2030` | 6,11 | 7,49 |
| Rótulo de métrica | `#8fb3c9`/`#0b2030` a 11,5 px, 7,49 | `#a9c6d8` a 13 px, **9,30** |
| Tag do multiselect | `#fff`/`#27c7e8`, **2,02 (reprova)** | `#e9f3fa`/`#12304a`, **12,06** (borda ciano 8,25) |
| Chip "indisponível" da strip | `#e9f3fa`/`#5f86a0` a 9,9 px, **3,45 (reprova)** | `#04121d`/`#5f86a0` a 11 px, **4,87** |
| `st.info` | `#85b8f8`/`#1e2a3d`, 7,02 (fora da paleta) | `#cfe6f3`/`#0b2030`, 12,87 |
| `st.warning` | `#fbd54f`/`#302917`, 10,12 | `#f5d68b`/`#2b2410`, 10,92 |
| `st.error` | (padrão do Streamlit) | `#ffb3b5`/`#2a1418`, 10,21 |
| Trilho do toggle desligado (≥ 3:1) | `rgba(233,243,250,.2)`: 1,76 no fundo / 1,81 no cartão, **reprova** | `#52748a`: **3,71** / 3,34 |
| Borda de campo (≥ 3:1) | 1.67: `rgba(233,243,250,.2)` sobre o campo = `#374a58`, **2,00** no fundo / 1,81 no cartão (o revisor mediu `#1d4a63`, 1,94) | `#4f7d98`: **4,14** / 3,74 / 3,49 no tile |
| F07 insignificante contra o mapa (≥ 3:1) | `#41586b`, **2,36 (reprova)** | `#5a7488`, **3,57** (baixa `#6fa8c7`: 6,74) |
| Traçado base da Tela 2 | ciano a 35 % (`#12576e`), **2,17 (reprova)** | ciano a 60 % (`#1a829d`), **3,93** |
| Nó com ΔP ≈ 0 | `#41586b`, 2,36 | `#5a7186`, 3,44 |

Pares novos, todos acima de 4,5:1 para texto: badges F07 7,05–7,98 (crítica 7,16; alta
7,98; média 7,73; baixa 7,59; insignificante 7,05); badge info 8,45; badges de ganho
6,30–8,09; texto do alerta sobre o tom `search` 10,74 e `warn` 9,90; ícones 7,16 / 7,32;
chips 12,87 (símbolo ✓ 9,31); `.aq-note` 10,92. Marcas de gráfico contra o mapa (≥ 3:1):
séries `#e9f3fa` 15,53 e `#9fb3c8` 8,12; sensores média 11,29, baixa 6,27, sem ganho 6,70;
anel `#ff7a59` 6,80; extremos de ΔP 6,25 e 6,65.

| Distinção (ΔE2000) | Visão | Antes | Depois |
|---|---|---|---|
| Seleção × sensor "baixa" | normal | **0,0** (mesmo hex) | 33,0 |
| Seleção × âmbar da escala ΔP | normal | 5,8 | âmbar removido |
| Anel × trechos candidatos | normal | 10,3 | mesma cor, de propósito (área de busca) |
| F07 baixa × crítica | deuteranopia | 5,0 | **36,4** |
| Extremos da escala ΔP | deuteranopia | 9,0 | **53,0** |
| Sensor média × dourado | deuteranopia | 3,7 | **23,4** |
| Pressões da evolução × seleção / área de busca | normal | 0,0 (mesmos hex) | 34,2 / 36,8 |
| Strip verde × vermelho | deuteranopia | 9,0 | cor mantida; "!"/"!!" é a pista sem cor |

### Ficou para a parte B (depois do merge da correção ao vivo)

Feito na seção "TUI-02 — parte B", exceto a altura do mapa no celular (segue em aberto).

- **P1.1** inteira: nova ordem da Tela 1 (nível e mapa na primeira dobra), mover KPIs
  estáticos para o subtítulo, mover a legenda técnica (ISO cru) para "Opções técnicas",
  juntar banner F04 e "Prioridade de ocorrência" num bloco `search`, remover o par
  duplicado de botões de trecho e dividir `risk_panel.render` em `render_band`/`render_lists`.
- **P2.5 na Tela 1**: juntar as pílulas "ao vivo", "Reprodução pausada · instante
  congelado" e as cores `.aq-pill.live/paused` propostas.
- **P2.2**: usar `theme.note()` no lugar do `st.info` sintético do topo da Tela 1.
- **P3 Tela 1**: legenda do mapa como chips só do modo ativo; métrica "Horizonte 12 meses"
  para a nota da seção; halo opcional dos candidatos sobre a camada F07.
- **Mobile**: altura do mapa sem detectar o viewport (em aberto no relatório).

### Testes

Testes ajustados (mesma exatidão de antes, só o formato novo):
- `test_mock_integration`: métrica RF e corte em pt-BR (`theme.number(..., 3)`, "0,25");
  na consulta detalhada, uma só manchete (`st.subheader`), a seção "Cadastro complementar
  — origem mock" no markdown e a vazão da hidráulica igual a `theme.number(vazão, 2)`,
  com a tabela localizada pela coluna "Grandeza".
- `test_scenario_from_monitoring`: o cabeçalho da Tela 2 traz o título e "Origem fixada ·
  amostra 5" e não traz `aq-pill paused`.

Execuções em 10/11/2026, PowerShell na raiz da worktree, PostgreSQL de desenvolvimento
compartilhado:
- Sem banco (`test_schematic_map`, `test_attention_service`, `test_ui_explicacoes`,
  `test_tela1_ao_vivo_ui`): `Ran 24 tests in 12.392s — OK (skipped=9)`.
- UI afetados com banco, sobre `fd43166`
  (`$env:PYTHONPATH="implement;implement/tests"; $env:AQUAGRAPH_POSTGRES_TESTS="1";
  .\.venv\Scripts\python.exe -B -m unittest test_mock_integration
  test_scenario_from_monitoring test_tela1_ao_vivo_ui test_sensor_planner_app
  test_ui_explicacoes test_schematic_map test_attention_service`):
  `Ran 56 tests in 275.798s — OK` (log em `ui-explicacoes-visual-tui02a-tests.log`).
- **Suíte completa: não concluída.** A execução única pedida
  (`discover -s implement/tests -p "test_*.py"`) foi encerrada pelo Claude Code porque a
  máquina ficou com pouca memória; o log parcial tinha só os primeiros testes, sem falha
  registrada, e foi descartado. Não foi falha dos testes, e a suíte não foi reiniciada por
  conta própria. Conferido depois, só leitura: nenhuma
  reprodução ficou em "executando". Pendente: rodar a suíte completa quando houver
  memória livre.

### Capturas "depois"

Playwright (Chrome headless, DPR 1, `locale="pt-BR"`), Streamlit em `127.0.0.1:8516`,
script `visual-review\cap_after.py`; saída em `visual-review\depois-A\` (páginas inteiras
`w1440-*.png` e `w390-*.png`, recortes em `tiles\`, estilos computados em `*-boxes.json`):

- Mesmas telas do relatório, sobre a reprodução pausada que o revisor usou
  (`net3-ao-vivo-20261110-122050`, cursor 36, só lida): Tela 1 visão geral, camada F07 +
  experimento RF, consulta detalhada; Tela 2 formulário, bomba, vazamento, sensores
  (formulário, resultado e "sem ganho", este só a 1440 px como no relatório).
- Ao vivo: `implement\tools\demo_ao_vivo.py --replay-id tui02a-ao-vivo-20261110
  --iteracoes 330` (sai sozinho e **pausa** a reprodução: estado final `pausada`, cursor
  11). `w1440-t1-live-first-fold.png` (amostra 5, "Acionar equipe técnica") e
  `w390-t1-live-*.png`.
- Medidas em todas as capturas: `scrollWidth` = largura da janela (390 e 1440) e nenhum
  elemento do tema além da borda direita (tabelas e gráficos excluídos da varredura).
  Computados: legenda `rgb(143,179,201)` opacidade 1; rótulo de métrica 13 px
  `rgb(169,198,216)` sem caixa alta; valor 28 px tabular; strip 11 px; tag do multiselect
  `rgb(233,243,250)` sobre `rgb(18,48,74)` com borda ciano; bordas de campo
  `rgb(79,125,152)`; banner F04 com borda esquerda `rgb(255,122,89)`; alerta "sem ganho"
  com borda esquerda `rgb(245,184,61)`; justificativas a 14 px.
- Recortes de verificação depois dos dois últimos ajustes (`fd43166`, `c403d43`), com
  `probe_suggest.py`: `w390-t2-flow-series.png`, `w1440-t2-flow-series.png` (4 rótulos
  de tempo sem sobreposição) e `w1440-t2-sensors-suggestions.png` (centro da linha = centro
  do botão nas 5 sugestões: 2958/2958 … 3182/3182). As páginas inteiras da Tela 2 foram
  capturadas sobre `2106388`, antes desses dois ajustes: a 390 px os rótulos de tempo das
  curvas ainda aparecem sobrepostos e, a 1440 px, a linha da sugestão ainda fica ~9 px
  abaixo do botão.
- Streamlit e lançador encerrados ao fim; porta 8516 livre.

## Integração (10/11/2026)

Base `853b6f6` (parte A). Dois merges `--no-ff`, sem push:

- **`d38fd54` — `merge(tela1-ao-vivo)`** (`c5c25f2`, `d75cd59`, `63395e7`: correções da
  revisão da TAV-05). Conflitos em `app.py`, `live_monitor.py`, `maintenance_prioritizer.py`,
  `priority_experiment_panel.py` e `risk_panel.py`, todos do tipo "ajuda da TUI-01 ×
  `persist_state`/`tracked_expander`". Ficaram os dois: `help=` de `help_texts` e
  `persist_state="page"` nos widgets da Tela 1 (reprodução, dataset, chave ao vivo, camada
  F07, filtro e seletor F07, seletor RF); expanders com `ui_state.tracked_expander`;
  formatação pt-BR, `aq-kpis-f07` e `CATEGORY_LABEL` da parte A. A branch ao vivo não
  acrescentou CSS: o selo âmbar usa `.aq-pill.paused`, já em tokens. Ajustes da integração:
  "Como ler esta tela", "Glossário" e "O que significa?" (expanders da TUI-01, também na
  Tela 1) passaram a `tracked_expander`, como os demais, para não fecharem na recarga ao vivo
  (`tracked_expander` repassa `icon`); `REPLAY_CHOICE` descreve o padrão novo (serviço ativo).
  Testes focados: `Ran 72 tests in 332.504s — OK`.
- **`0dd7529` — `merge(f06-sensores-virtuais)`** (`dac1c71`, `bf72b6a`). Conflito em
  `sensor_planner.py`: `min_value` com o piso (0,2 mca / 0,1 L/s) da F06 e `help=` da TUI-01;
  o texto do piso foi para `help_texts.threshold`, lido de `MIN_*_THRESHOLD_*`. Verificações
  em chips (parte A) com os textos novos da F06 (`verification["plan"]`, "simuladas sem
  sensores, só ao executar"). Glossário e `SENSOR_REVIEW` alinhados. No
  `test_ui_explicacoes`, o patch do limiar padrão passou de 0,2 para 0,3 mca, porque o texto
  do piso (0,2 mca) deixaria a verificação vazia; o piso ganhou verificação própria.
  Testes focados: `Ran 76 tests in 453.647s — OK`.

## TUI-02 — parte B (10/11/2026)

Commits: `db58021` (parte B), `7e5c783` (cabeçalho e cache, revisão r2 itens 1 e 3),
`73d652d` (serviço parado, revisão r2 item 2) e este relatório. Só apresentação, exceto
`run_status.stalled` (item 2 da revisão r2, abaixo). Nenhum aviso de dado sintético, mock,
heurística ou limitação removido; `persist_state`, `tracked_expander` e chaves de sessão
mantidos; nenhuma dependência nova.

### O que mudou

| Item | Onde | O que mudou |
|---|---|---|
| P1.1 ordem | `app.main`, `render_map`, `render_search` | Cabeçalho → nota sintética → linha de controles (Acompanhar ao vivo · Opções técnicas · Como ler · Glossário) → linha curta "Instante exibido dd/mm/aaaa HH:MM UTC · amostra N · mapa, ficha e detalhes usam este instante" + texto do acompanhamento → faixa do nível e histórico → linha do mapa `[2.3, 1.7]` (mapa \| Área de busca, ficha, evolução) → expander "Prioridade preventiva gravada nesta avaliação · Top 5 F07 e RF" → seção F07 → expander RF → "Limitações e método da avaliação agendada" → "Registros sem vínculo" (também na consulta detalhada). |
| P1.1 painel | `risk_panel.py` | `render` dividido em `render_band` (faixa, histórico, "amostra ainda não avaliada"), `operational` (prioridade de ocorrência gravada, para o bloco de busca), `render_lists` (Top 5 F07/RF) e `render_limits`. Payload intacto. |
| P1.1 área de busca | `app.render_search`, `theme.alert(extra=)` | Banner F04 + níveis A/B/C em chips + "Prioridade de ocorrência · avaliação agendada da amostra N" num só `alert(kind="search")`; o texto "Anomalia descritiva — não é vazamento confirmado nem detecção F10…" integral. Um só conjunto de botões "Inspecionar trecho X" (`candidate-<id>`, `width="content"`, F04 + gravados sem repetir); o par "Ver no mapa · trecho" saiu. |
| P1.1 KPIs | `render_header` | "117 tubulações · 65,7 km (modelo Net3, não cadastro real)" no subtítulo, com `title=` = `KPI_PIPES` + `KPI_LENGTH`; a fileira de 4 métricas saiu. Instante e amostra: pílula + linha curta com `help=` (`help_texts.instant_line` = `KPI_INSTANT` + `kpi_sample`). |
| P1.1 legenda técnica | `technical_caption` | Origem hidráulica, estado com acento e "Disponibilizada em" (dd/mm/aaaa HH:MM:SS UTC) dentro de "Opções técnicas". |
| P2.2 | `theme.note` | Nota sintética compacta (32 px a 1440) no lugar do `st.info` (56 px). |
| P2.5 Tela 1 | `theme.py`, `live_monitor.status_pill` | Selo único (já da correção ao vivo) com as cores do relatório: `live` `#9ff0c0`/`#0d2a22` (11,45:1), `paused` `#f5d68b`/`#2b2410` (10,92:1) e `stalled` com borda âmbar tracejada e ponto vazado (pista sem cor). A marca encolhe e o subtítulo quebra em 2 linhas para as 3 pílulas caberem na linha do título (cabeçalho de 117 para 90 px). |
| Revisão TAV-05 item 9 | `theme.F07_LABEL`, badges | Rótulo acentuado único (painel, tabela F07, legenda); badge F07 com ponto na cor exata da camada do mapa (ponto ≥ 3:1 sobre o badge, texto 7,05–7,98:1). |
| Item 10 | `theme.CHART`, `history_figure` | `separators=",."` em todos os gráficos (eixos "40,1", "20,2"); hover "dd/mm/aaaa HH:MM"; `uirevision="pipe-history:<nós>"` estável (já da parte A, agora testado). |
| Item 11 | `theme.py` | Célula neutra da faixa `#04121d` sobre `#5f86a0` = 4,87:1 (parte A); verificado em teste com o cálculo WCAG. |
| P3 legenda | `schematic_map.legend_items`, `theme.legend` | Chips só do modo ativo: sem F07 (selecionado, demais, área de busca); com F07 (selecionado, 5 categorias, tracejado, halo). `MAP_HINT` curto no lugar de `MAP_LEGEND`. |
| P3 horizonte | `maintenance_prioritizer` | "horizonte 12 meses · propensão relativa, não probabilidade calibrada (PND-011)" na nota da seção; métrica fixa "Horizonte" removida (3 métricas). |
| P3 halo | `map_figure` | Camada F07 ligada: halo `rgba(255,122,89,0.35)` de 9 px sob cada candidato (menos o selecionado), sem hover/clique (`hoverinfo="skip"`, sem `customdata`). |
| Mapa | `render_map` | Título "Mapa operacional · Net3 · esquemático, sem fundo cartográfico" e a chave F07 na mesma linha (`st.container(horizontal=True)`). |

### Revisão r2 da `feature/tela1-ao-vivo` (pedido do coordenador)

1. **Cabeçalho sumindo a cada recarga ao vivo (importante)** — `7e5c783`. O último
   cabeçalho (por tela, `session_state`) é reposto logo depois do `st.empty()` e substituído
   depois do snapshot; a linha de status é criada só depois das consultas; a legenda técnica
   também é reposta. Medido no navegador (`visual-review\measure_b.py`, 1440×900, a cada
   0,1 s por 70 s com 3 recargas ao vivo; quadro "faltando" = sem `.aq-pill` ou sem título):

   | | Quadros sem cabeçalho | Duração por recarga | Topo da nota / do mapa |
   |---|---|---|---|
   | Antes | 23 de 665 | 0,74 · 0,85 · 0,86 s | 173 e **74** px / 711 e **611** px |
   | Depois | **0 de 645** | — | sempre 173 px / sempre 711 px |

2. **Falso "serviço parado?" depois de pausar e retomar (menor)** — `73d652d`.
   `run_status.stalled` = `executando` e `worker_idle_s` (idade de `last_real_at`) > 15 s
   (`STALL_IDLE_S`); `worker_idle_s` é campo novo e aditivo. Contrato
   (`contracts/replay-temporal.md`) e `docs/decisoes.md` atualizados. Prova com o lançador
   rodando (`visual-review\pause_resume_check.py`): pausa de 60 s e retomada → 40 leituras em
   40 s, nenhuma `stalled`, última liberação até 88,7 s (a regra antiga acusaria), worker no
   máximo 1,9 s sem atividade. Serviço morto de fato (lançador encerrado à força, sem pausar):
   selo "stalled" em 17,3 s (`w1440-t1-stalled-first-fold.png`).
3. **Abrir/fechar expander com estado recarrega a página inteira (menor)** — custo
   documentado e reduzido em `7e5c783`. Leituras de uma execução sem amostra nova
   (`scratchpad\timing_rerun.py`, medianas de 3): `replays()` 0,136 s (941 reproduções,
   324 KiB), `datasets()` 0,224 s, `run_status()` 0,107 s, `risk_overview()` 0,105 s,
   `pipe_history()` 0,111 s, RF `inspect`+`rank` 0,37 s, F07 0,058 s; traçado e resumo em cache
   (≤ 0,002 s); soma ≈ 1,1 s, mais o desenho do Streamlit/Plotly. `replays()` e `datasets()`
   passaram a um cache curto **por sessão** (5 s; sessão nova sempre lê do banco): ~0,36 s a
   menos por execução. Nada que dependa da amostra exibida é cacheado. No navegador, clique
   em "Valores da ficha em tabela" até a execução terminar: antes mediana 2,17 s (6 cliques);
   depois 1,79 s (10 cliques, 1,39–2,10 s), com outra sessão rodando testes e navegador na
   máquina (medida ruidosa: uma série intermediária deu 2,96 s). O resto do custo é a recarga
   completa do Streamlit (mapa, tabelas, RF); evitar a recarga exigiria expander sem estado,
   que voltaria a fechar na recarga ao vivo.

### Verificação no navegador

Playwright 1.65.0 (venv `scratchpad\pw`, fora do repositório), um Chrome headless por vez,
`locale="pt-BR"`, Streamlit em `127.0.0.1:8520`. Reproduções novas com
`implement\tools\demo_ao_vivo.py` (30 s/h): `tui02b-ao-vivo-20261110` (terminou sozinha e
pausou no cursor 53) e `tui02b-ao-vivo-b2-20261110` (lançador encerrado à força para a prova
do serviço parado e depois pausado com `tools/replay_db.py control … pause`, cursor 33).
Streamlit encerrado ao fim; porta 8520 livre. Capturas no scratchpad da sessão,
`visual-review\depois-B\` (páginas inteiras e recortes em `tiles\`, medidas em
`*-measures.json`), script `visual-review\cap_after_b.py`:

- 1440 px: `t1-first-fold`, `t1-f07-first-fold`, `t1-overview`, `t1-priority-rf`,
  `t1-detail`, `t1-roundtrip-after`, `t1-stalled-first-fold`, `t2-form`,
  `t2-result-pump`, `t2-result-leak`, `t2-sensors-form`, `t2-sensors-result`.
- 390 px: as mesmas da Tela 1 (sem ida e volta e serviço parado) e da Tela 2.
- **Mapa na primeira dobra a 1440×900:** topo do mapa em y = 726 px (antes da parte B,
  1854 px), com faixa do nível (y 448), histórico (596) e o começo do bloco "Área de busca"
  (721) na mesma dobra; a ficha começa em 1357 px, logo abaixo, na coluna da direita. A
  390 px o mapa começa em 1472 px (antes 4056).
- **Sem rolagem horizontal:** `scrollWidth` = 390 em todas as capturas a 390 px (Tela 1,
  F07 + RF, consulta detalhada, Tela 2 formulário, bomba, vazamento, sensores) e nenhum
  elemento do tema além da borda (tabelas e gráficos fora da varredura); idem a 1440.
- **Regressão do bloqueante (ida e volta da Tela 2):** ao vivo e camada F07 ligados e
  "Opções técnicas" aberto; 3 idas e voltas à Tela 2 com reprodução, chave ao vivo, camada
  F07 e expander corretos logo ao voltar e de novo 6 s depois (3/3), enquanto as amostras
  avançavam de 6 para 7 (`w1440-roundtrip-measures.json`).
- Estilos medidos: selo `stalled` com borda `dashed rgb(245,184,61)`, fundo
  `rgb(43,36,16)`, texto `rgb(245,214,139)`.
- As capturas da Tela 2 a 1440 px foram feitas antes de `7e5c783`/`73d652d` (o cabeçalho
  e o selo mudam só durante recargas e no estado parado; o layout é o mesmo). As de 390 px
  são anteriores aos dois últimos ajustes de CSS (4 px sob a nota sintética e alinhamento do
  título do mapa com a chave F07); as de 1440 px da Tela 1 já os incluem.

### Testes (reais)

PowerShell na raiz da worktree, PostgreSQL de desenvolvimento compartilhado:
- Sem banco (`test_schematic_map`, `test_tela1_ao_vivo_ui`, `test_ui_explicacoes`):
  `Ran 29 tests in 8.155s — OK (skipped=13)`.
- Focados com banco, árvore final (= `73d652d`):
  `$env:PYTHONPATH="implement;implement/tests"; $env:AQUAGRAPH_POSTGRES_TESTS="1";
  .\.venv\Scripts\python.exe -B -m unittest -v test_tela1_ao_vivo_ui test_mock_integration
  test_scenario_from_monitoring test_sensor_planner_app test_ui_explicacoes test_sensor_no_gain
  test_virtual_sensor_invariance test_schematic_map` → `Ran 81 tests in 249.646s — OK`
  (log em `ui-explicacoes-visual-tui02b-tests.log`). Rodada anterior, antes das correções
  r2: `Ran 80 tests in 441.811s — OK`.
- Testes novos ou ajustados (sem enfraquecer): ordem da primeira dobra
  (`assert_first_fold_order`); cabeçalho com "117 tubulações · 65,7 km" e ausência das
  métricas antigas; linha curta com `help=` = `instant_line`; `title=` do subtítulo; legenda
  por modo; botão único `candidate-<id>` (e nenhum `risk-pipe-*`); badge F07 acentuado com a
  classe da categoria; contraste do selo, da faixa e CSS dos badges; `operational()` sem
  recalcular; halo e legenda (`test_schematic_map`); `separators`/`uirevision`; piso do
  limiar seguindo as constantes; `test_pausar_e_retomar_com_servico_ativo_nao_e_servico_parado`.
- **Commits intermediários:** `db58021` e `7e5c783` foram montados a partir da árvore
  testada, retirando as mudanças dos commits seguintes; só a árvore final foi testada com
  banco (a intermediária `db58021` passou nos testes sem banco).
- **Suíte completa: não executada**, por orientação (memória da máquina); o coordenador
  vai rodá-la. Executada depois do code review, sobre `a644030`: ver "Suíte final".

### Limitações

- A 1440×900 o mapa aparece na primeira dobra com ~175 px de altura (o restante abaixo); a
  ficha fica logo abaixo da dobra, na coluna da direita. A legenda das regras de nível (2
  linhas) e a linha de status ao vivo foram mantidas visíveis, por serem explicações da
  TUI-01 e da correção ao vivo.
- Os chips A/B/C ocupam 3 linhas na coluna de 528 px (o "B" é longo); o texto dos níveis
  foi mantido.
- A coluna do mapa fica mais curta que a da direita (área de busca + ficha + evolução);
  sobra espaço sob a lista de trechos a 1440. Foi mantida a ordem pedida.
- A estimativa "próxima em ~N s" logo depois de retomar uma pausa conta a partir da última
  liberação (antes da pausa) e mostra "a qualquer instante" até a amostra seguinte.
  Corrigido depois, no code review (item 8, `a644030`): a tela passa a dizer "próxima sem
  estimativa".
- Tabela F07 (`ProgressColumn` "%.3f") ainda mostra ponto decimal (canvas do
  `st.dataframe`); fora do escopo desta parte.
- Altura do mapa no celular sem detectar o viewport: em aberto, como no relatório do
  revisor.

## Code review (high) — TUI-03 (10/11/2026)

Revisão do diff completo `origin/main...feature/ui-explicacoes-visual`, nível high. Dez
achados: seis corrigidos pelo revisor em `93d6e2f` e os quatro restantes em `a644030`.
Nenhum mudou limiar, regra de risco, cálculo hidráulico ou campo de contrato de dados. Os
itens 7 e 8 mudam valores devolvidos por `run_status` (consulta da Tela 1, papel leitor) e
estão descritos em `contracts/replay-temporal.md`, adendo 1.2. O item 9 substitui parte do
P2.3 da TUI-02 parte A (tabelas da Tela 2 e da RF).

| # | Achado | O que foi feito | Commit |
|---|---|---|---|
| 1 | `risk_monitor.truncated` truncava com `math.floor(valor × 100) / 100` em ponto flutuante: 0,29 virava 0,28 e 1,15 virava 1,14 no motivo gravado, no painel e no lançador | Trunca pela representação decimal mais curta do float (`Decimal(repr(valor))`, `ROUND_FLOOR`). Continua truncando: 9,996 aparece 9,99 e não cruza o limiar | `93d6e2f` |
| 2 | A lacuna de cadastro (`_cadastre_gap`) era calculada duas vezes em cada avaliação, uma para o F07 e outra para a RF | Calculada uma vez em `assess` e repassada às duas listas, com o mesmo motivo | `93d6e2f` |
| 3 | `evaluate_virtual_sensor` (contrato §5.2B) chamava `evaluate_sensors`, que ranqueia os 209 pontos da rede e monta a transparência só para devolver um ponto | Avalia só o ponto pedido (`_assess` + `_recommendation`); o ranking continua em `evaluate_sensors` | `93d6e2f` |
| 4 | `sensor_evaluation` tinha uma cópia de `_natural` (ordem natural dos IDs) | Reutiliza `scenario_runner._natural` | `93d6e2f` |
| 5 | `app.instant` só repassava para `theme.instant` | Função removida; `app.py` chama `theme.instant` direto | `93d6e2f` |
| 6 | A evolução do trecho relia `pipe_history` do banco a cada interação da página (abrir expander, clicar em botão) | A janela fica na sessão, por reprodução, trecho, nós, amostra exibida e tamanho (24). Amostras liberadas não mudam; só trocar de trecho ou de amostra consulta de novo | `93d6e2f` |
| 7 | `run_status` lia sempre a view `aq_operational.risk_assessments`. Num banco sem a migração 005 a consulta falhava e o acompanhamento ao vivo parava | A view só é lida se `to_regclass` a encontrar (o "existe" fica lembrado, porque o schema não regride). Sem a 005, `latest_assessed` volta nulo e o acompanhamento continua | `a644030` |
| 8 | Depois de pausar e retomar, a estimativa contava a partir da última liberação, anterior à pausa, e a tela mostrava "próxima a qualquer instante" até sair a amostra seguinte | `next_release_in_s` fica nulo quando já passou mais de um período mais 5 s (`ESTIMATE_MARGIN_S`) desde a última liberação. A view não expõe o tempo ativo, então não há estimativa honesta nesse caso. A tela diz "próxima sem estimativa (retomada após pausa ou atraso do agendador)" | `a644030` |
| 9 | Na TUI-02 parte A, as tabelas de maiores variações (Tela 2) e as tabelas de ablação e métricas da RF viraram texto em pt-BR. O clique no cabeçalho passou a ordenar como texto ("10,5" antes de "9,1") | Colunas numéricas de novo (2 casas na Tela 2, 3 na RF; valor ausente fica vazio, não vira zero) com `NumberColumn(format="localized")`, que mostra vírgula decimal no navegador em pt-BR. `help_texts.column_help` ganhou o parâmetro `numeric` | `a644030` |
| 10 | `delta_map_figure` recalculava o limite da escala de ΔP que `render_result` já tinha calculado para o título "escala relativa ±X mca" | O mapa recebe `bound=` do chamador: título e escala de cor usam o mesmo valor, sem cálculo repetido | `a644030` |

Testes novos do code review: `RunStatusTests` em `implement/tests/test_tela1_ao_vivo_ui.py`
(3 testes sem banco: estimativa dentro do período, sem estimativa depois de pausa ou atraso,
acompanhamento sem a migração 005). O resultado está na seção "Suíte final".

## TUI-04 — documentação (10/11/2026)

Só arquivos `.md`; nenhum código, SQL, configuração ou log mudou. Cada status cita o código
desta branch ou da `main` (`9e54a84`) e a evidência dos relatórios; DEC-028/029/030 seguem
provisórias, e nada foi apresentado como validação operacional. Os números são os mesmos em
todos os documentos: 30 ou 60 s por hora simulada; limiares de 10 e 20 mca; ponto de
atenção a partir de 1 mca; sensores com 0,5 mca e 1,0 L/s, piso 0,2 mca e 0,1 L/s;
horizonte de 0 a 24 h.

| Documento | O que mudou |
|---|---|
| `README.md` | Estado de 10/11 (main × branch), demonstração ao vivo em dois terminais, árvore de pastas com serviços, UI, ferramentas, `testing.md` e o plano; o estado de 07 a 09/11 virou histórico |
| `docs/plano-feedback-po-2026-11-10.md` | Status "Concluído na branch, aguardando integração pelo PO" e seção 6, Resultado, de P1 a P9, com o que ficou pendente |
| `docs/requirements.md` | RF-002/003/004/005/006/007/012/013/014 e RNF-006/014 revistos; evidências E5 a E7 |
| `docs/validacao.md` | CA-019 verificado no recorte técnico local; CA-020 com sensores virtuais e Tela 1 ao vivo; CA-008 integrado; E5 a E7; nota sobre a conferência em navegador headless |
| `docs/testing.md` | Estado por branch até a suíte final, suítes novas, comando de 10/11, migrações 001 a 005, memória, concorrência e acúmulo de reproduções no banco de desenvolvimento |
| `docs/arquitetura.md` | §3.1.2 (duas telas e diagrama), recortes dos módulos 4-A/4-B/4-C e das telas, mapa de maturidade (Diagnóstico 4-A, Observabilidade 4-B, Risco 4-C, Interface Camada 6) |
| `docs/produto.md` | §8.1, recorte demonstrável das duas telas, separado do objetivo |
| `docs/implantacao.md` | Estado da main e da branch, migrações 004/005, §1.3 com o lançador ao vivo, avaliação no serviço |
| `docs/roadmap.md` | Estado de 10/11 e coluna de estado por funcionalidade |
| `docs/decisoes.md` | DEC-028/029/030 com a PND de ratificação, a integração e os ajustes do code review; DEC-023 e DEC-029 com a apresentação da TUI-02 parte B |
| `docs/pendencias.md` | PND-024 (DEC-028) e PND-025 (DEC-029); PND-017/018/023 atualizadas |
| `docs/dados.md` | Avaliações agendadas de risco no grupo Histórico e Eventos |
| `docs/specs/README.md` e F02 a F07 | Status reais no índice; seção do recorte de 10/11 em F02, F03, F04, F05 e F07; integração na F06; notas nas tarefas; horizonte da T05-10 corrigido para 0 a 24 h |
| `contracts/README.md`, `contracts/replay-temporal.md` | Índice e versões dos contratos; `run_status` com os ajustes do code review |
| `docs/RELATORIO_REVISAO_TECNICA_AQUAGRAPH.md` | Nota curta no topo sobre o que estes trabalhos resolveram |
| Este relatório | Code review, TUI-04 e suíte final |

Commits: `c9d7d08`, `f786d63`, `7f1fd9e`, `3a6116a`, `ce17cdc`, `4412d9d`, `7261305`,
`22840fc`, `7545141`, `275c701` e o commit desta seção.

## Suíte final

Execução única da suíte completa com PostgreSQL sobre a árvore final desta branch, feita
pela coordenação. O resultado real é registrado abaixo do marcador.

<!-- SUITE-FINAL -->

- **Código:** `a644030`. Depois dele, só um commit de código: `12542a0` (linha de controles da
  Tela 1 alinhada no topo; abrir o Glossário empurrava os controles ~1.500 px para baixo), verificado
  pelos testes de interface afetados (`test_ui_explicacoes`, `test_tela1_ao_vivo_ui`,
  `test_mock_integration`: `Ran 45 tests in 272.707s — OK`) e por captura no navegador. Os demais
  commits mudam só documentação.
- **Ambiente:** raiz da worktree, PowerShell, PostgreSQL de desenvolvimento compartilhado,
  sem outras suítes concorrentes.
- **Comando:** `$env:PYTHONPATH="implement"; $env:AQUAGRAPH_POSTGRES_TESTS="1";
  .\.venv\Scripts\python.exe -B -m unittest discover -s implement/tests -p "test_*.py"`
- **Resultado:** `Ran 203 tests in 664.365s — OK`. Base `origin/main` `9e54a84`: 118
  testes aprovados.
- **Log:** `implement/reports/ui-explicacoes-visual-suite-final.log`, versionado pela
  coordenação.
