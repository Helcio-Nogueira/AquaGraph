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
