# Entrega — F06: Sensores novos (virtuais) na Tela 2

Data: 2026-11-10. Branch `feature/f06-sensores-virtuais` (worktree própria),
base `origin/main` @ 9e54a84. Decisão: DEC-030 (provisória — aguarda
ratificação do PO). Pedido: “faltou uma opção de acrescentar mais sensores na
intervenção hipotética” / “ganho de sensitividade com novos sensores”.

## Tarefas

- **T06-01** — `implement/src/services/sensor_evaluation.py`: a partir da origem
  fixada da Tela 2, duas hipóteses no mesmo horizonte, executadas pelo serviço
  F05 (`run_scenario`, execução pareada WNTR/EPANET 2.2 com as verificações de
  reprodução e pré-origem): **detecção** (sem evento × vazamento de Q L/s no
  trecho de origem) ou **discriminação** (vazamento no trecho de origem ×
  vazamento em outro trecho). Por sensor virtual (nó → pressão em mca; trecho →
  vazão em L/s): série das duas hipóteses, maior |Δ| e instante, limiar do
  instrumento configurável (0,5 mca / 1,0 L/s), ganho `min(1, |Δ|/(5·L))` e
  prioridade; 5 sugestões ponto a ponto sobre as 92 junções e 117 tubulações.
  Controles que mudam de estado entre as hipóteses são sinalizados.
- **T06-02** — `RecomendacaoSensor.sem_ganho` (contrato 2.12): |Δ| < limiar ⇒
  `sem_ganho = true`, ganho 0, prioridade baixa e justificativa com o texto do
  CA-008 e fatos topológicos do ponto (`element_catalog` no runner).
- **T06-03** — Tela 2: terceira opção “Sensores novos (virtuais)” no rádio
  “Tipo de intervenção” (`implement/src/ui/sensor_planner.py`), aviso de que o
  sensor virtual não altera a rede, controles de modalidade, vazão, outro trecho,
  nós/trechos (padrão: pontas e o próprio trecho de origem), limiares e o mesmo
  horizonte; “Resultado Pendente de Execução” antes de executar; resumo, tabela
  por sensor, curvas H1 × H2, mapa `sensor_map_figure` com classe de ganho e
  sugestões S1–S5, clique no mapa e botões para acrescentar, JSON das
  recomendações. Trocar sensores ou limiares reavalia sem nova simulação.
- **T06-04** — painel ao lado do mapa: justificativas por sensor, método,
  limitações e ausências.
- **T06-05** — `implement/tests/test_sensor_no_gain.py` (CA-008).
- **T06-06** — `implement/tests/test_virtual_sensor_invariance.py`.
- AppTest da Tela 2 com PostgreSQL real: `implement/tests/test_sensor_planner_app.py`.

## Evidências — números observados (Net3, fixture da amostra 5, trecho 101)

H1 sem evento × H2 vazamento de 10 L/s no trecho 101, horizonte 6 h
(01/11 05:00 → 11:00), limiares padrão:

| Sensor virtual | Maior \|Δ\| | Instante | H1 / H2 no pico | Ganho | sem_ganho | Prioridade |
|---|---|---|---|---|---|---|
| Pressão · nó 60 | 0,003342 mca | +6 h | 65,7963 / 65,7929 mca | 0 | true | baixa |
| Vazão · trecho 233 | 0,000000 L/s | +0 h | 289,0793 / 289,0793 L/s | 0 | true | baixa |
| Pressão · nó 10 | 0,382906 mca | +6 h | 28,8542 / 28,4713 mca | 0 | true | baixa |
| Pressão · nó 101 | 0,391743 mca | +6 h | 41,8070 / 41,4153 mca | 0 | true | baixa |
| Vazão · trecho 101 | 5,009125 L/s | +3 h | 206,0362 / 211,0453 L/s | 1,0 | false | alta |

- Nó 60: ligado diretamente ao reservatório River pelo trecho 60 e adjacente à
  bomba 335 — ponto isolado (CA-008; |ΔP| < 0,2 mca). Trecho 233: ramal que só
  abastece o nó 203; no modelo demand-driven a vazão é a demanda do ramal.
- Com 30 L/s no mesmo trecho: pressão no nó 101 |Δ| 1,169830 mca → ganho
  0,4679, prioridade média (o ganho depende da hipótese, não só do lugar).
- Sugestões (10 L/s): S1 vazão 101 (5,009 L/s), S2 vazão 20 (3,732), S3 vazão
  133 (3,732), S4 vazão 131 (3,703), S5 vazão 129 (3,667); 21 de 209 pontos da
  rede superam o limiar — nenhum de pressão: com 10 L/s em 6 h a maior
  variação de pressão na rede é 0,392 mca (nó 101), abaixo do limiar de
  0,5 mca. Só os reservatórios (River, Lake) têm carga fixa; o nível dos tanques
  evolui com o balanço de vazões (ver correções da revisão).
- Discriminação 101 × 177 (10 L/s, 6 h): nó 60 |Δ| 0,002739 mca (sem ganho);
  vazão 177 |Δ| 6,432281 L/s (ganho 1,0); sugestões 175/177/173 empatadas
  (mesmo caminho — redundância declarada).
- Verificação F05 reaproveitada: reprodução 0,0 mca / 1,5e-5 L/s; pré-origem
  ≤ 3,8e-6 mca / 3,0e-5 L/s (5 passos).
- Horizonte de 24 h com vazamento de 10 L/s em 177: a bomba 335 e o trecho 330
  mudam de estado num passo (75600 s) entre as hipóteses; o nó 601 chega a
  |Δ| 26,49 mca. A tela avisa que parte do Δ vem do acionamento do controle.

Navegador (Chrome, reprodução `net3-integracao-mocks-v1`, amostra 53, trecho
101, 10 L/s, 6 h): pendente antes de executar; após executar, 3 sensores,
“Sem ganho 2 de 3”, melhor ponto “Trecho 101 · 1,00”, “21 de 209”; mapa com
losango verde no trecho 101, pontas cinza e S1–S5; clique no nó 105 acrescentou
o sensor e reavaliou na hora (“3 de 4”), sem nova simulação.

## Testes

Focados (sem banco, exceto o AppTest), durante o desenvolvimento:

```text
PYTHONPATH=implement ./.venv/Scripts/python.exe -B -m unittest discover -s implement/tests -p "test_sensor_no_gain.py" -v
Ran 12 tests in 7.598s — OK
... -p "test_virtual_sensor_invariance.py" -v
Ran 4 tests in 7.846s — OK
AQUAGRAPH_POSTGRES_TESTS=1 ... -p "test_sensor_planner_app.py" -v
Ran 1 test in 42.848s — OK
```

Suíte completa, uma vez, com PostgreSQL (log: `f06-sensores-virtuais-tests.log`):

```text
PYTHONPATH=implement AQUAGRAPH_POSTGRES_TESTS=1 ./.venv/Scripts/python.exe -B -m unittest discover -s implement/tests -p "test_*.py" -v
Ran 135 tests in 970.246s
FAILED (errors=3)
```

- 135 = 118 da base + 17 novos; 132 aprovados, 0 ignorados. Os 17 novos
  (12 + 4 + 1) e os 13 da F05 (`test_scenario_from_monitoring.py`) passaram.
- Os 3 erros são `RuntimeError: AppTest script run timed out after 20/30(s)` em
  `test_mock_integration.ComplementaryPostgresTests` (Tela 1):
  `test_mapa_lista_ficha_detalhe_e_retorno_usam_mesmo_trecho`,
  `test_ranking_preventivo_f07_na_tela1_sem_rebaixar_incompletos` e
  `test_streamlit_real_desconhecidos_historico_e_rerun_sem_avancar`.
- Diagnóstico (2026-11-10, mesma máquina): outras suítes rodavam em paralelo no
  mesmo PostgreSQL de desenvolvimento (488 reproduções e 563.667 linhas em
  `aq_operational.nodes` acumuladas). A consulta `snapshot` da Tela 1 levou
  17,9 s sozinha. Primeira renderização da Tela 1 no AppTest, medida sem limite
  e alternando as árvores: base 9e54a84 exportada por `git archive` 26,4 s e
  32,4 s; esta branch 28,3 s e 25,9 s — ambas acima do limite de 20 s desses
  testes. A importação dos módulos da Tela 2 custa 0,04–0,05 s na base e
  0,07–0,13 s nesta branch (sem carregar WNTR nem networkx). Reexecutar o
  módulo isolado nesta branch deu 5 erros do mesmo tipo; dois desses testes
  passaram na base às 11:57 e um falhou na branch às 11:59. Conclusão: os
  timeouts vêm do ambiente compartilhado, não da F06; precisam de nova
  execução com o banco sem concorrência (ou limpeza das reproduções de teste).

## Correções da revisão (2026-11-10, commit `fix(f06)`)

Revisão independente aprovou com ressalvas; corrigido nesta branch:

1. **Piso do limiar (CA-008).** O serviço aceitava qualquer limiar > 0: com
   0,01 mca, 83 junções com |ΔP| < 0,2 mca saíam “com ganho” (80 de prioridade
   alta; nó 15 com 0,0472 mca — conferido). O teste antigo aceitava 0,001 mca,
   na ordem do ruído de convergência da F05 (até 1e-2). Agora o serviço recusa
   pressão < 0,2 mca e vazão < 0,1 L/s; a tela usa o mesmo mínimo
   (`MIN_PRESSURE_THRESHOLD_MCA` / `MIN_FLOW_THRESHOLD_LS`). Testes:
   `test_limiar_abaixo_do_piso_e_recusado` e `test_limiar_configuravel_muda_so_a_classificacao`
   (nó 10: sem ganho com 0,5 mca, com ganho com 0,3 mca; nó 60 sem ganho até no piso).
2. **Tanque não tem carga fixa.** O contexto só diz “carga fixa no modelo” para
   reservatório; para tanque: “o nível do tanque evolui com o balanço de vazões
   e amortece variações de pressão nas vizinhanças”. Teste
   `test_contexto_de_tanque_nao_e_carga_fixa`: origem 5, trecho 177, 30 L/s,
   24 h — nó 20 (junto ao tanque 3) varia 0,8582 mca e sai com ganho, sem
   “carga fixa” no texto. A frase “os tanques fixam a carga” deste relatório
   foi corrigida.
3. **Metade do trecho dividido.** “Montante/jusante” só vale quando a vazão vai
   do nó inicial ao final; o texto agora diz “metade ligada ao nó inicial do
   INP (ID original)”. Observação fora do recorte F06: a legenda e um
   comentário da F05 (`scenario_entry.py`, `scenario_runner.py`) ainda dizem
   “metade de montante”.
4. **Invariância não tautológica.** `test_series_sao_as_de_run_scenario_sem_sensores`
   compara as séries avaliadas com as de `run_scenario` chamado diretamente
   (detecção e discriminação), igualdade exata.
5. **Proximidade (spec §8).** As pontas do trecho (0,38/0,39 mca) estão entre os
   maiores ΔP da rede; saem sem ganho só pelo limiar de 0,5 mca. A spec agora
   diz isso.
6. **Documentos.** RF-006/RF-011 (`docs/requirements.md`), status da F06
   (`docs/specs/README.md`), PND-023 (`docs/pendencias.md`, próximo número livre:
   PND-020..022 existem em `origin/feature/mvp-aquagraph`) e N-010 em
   `mocks/README.md`.
7. **UI.** Novo AppTest `test_discriminacao_e_volta_a_pendente_ao_mudar_hipoteses`:
   discriminação 101 × 177 (2 execuções pareadas, 4 simulações), volta a
   pendente ao trocar outro trecho (177 → 113), horizonte (6 → 3 h) e modalidade.
   A revisão e o resultado mostram o custo de cada modalidade. A referência
   repetida na discriminação foi mantida: serve de conferência cruzada e custa
   ~0,2 s (DEC-030).

Testes após as correções (sem a suíte completa, por orientação da coordenação):

```text
PYTHONPATH=implement ./.venv/Scripts/python.exe -B -m unittest discover -s implement/tests -p "test_sensor_no_gain.py" -v
Ran 14 tests in 14.471s — OK
... -p "test_virtual_sensor_invariance.py" -v
Ran 5 tests in 11.701s — OK
AQUAGRAPH_POSTGRES_TESTS=1 ... -p "test_sensor_planner_app.py" -v
Ran 2 tests in 143.720s — OK
AQUAGRAPH_POSTGRES_TESTS=1 ... -p "test_scenario_from_monitoring.py" -v
Ran 13 tests in 118.133s — OK
```

## Limitações

- Hipóteses: só vazamento (demanda fixa, demand-driven) e “sem evento”;
  consumo anômalo, manobras e ruptura não são hipóteses desta avaliação.
- Limiares assumidos (não medidos); CA-008 cita 0,2 mca (agora o piso), o padrão
  é 0,5 mca (plan.md) — ratificação do PO pendente (DEC-030, PND-023).
- Sugestões ponto a ponto, sem otimização combinatória; ganhos não se somam.
- CA-016 parcial: escolha e avaliação usam as mesmas hipóteses; T06-08 não
  cadastrada.
- Sem sensores físicos de pressão/vazão na Net3; os 6 acústicos do mock estão
  desativados e a acústica não é simulada.
- Candidatos: junções (pressão) e tubulações (vazão); nível de tanque, bombas e
  válvulas fora. Clique no mapa só no resultado (depois de executar).
- Recomendações ficam na sessão; nada é persistido.

## Mudança de contrato

Contrato 2.12: campo opcional `sem_ganho` (`null` = não avaliado) com
invariantes; exemplos JSON atualizados; §5.2B documenta a assinatura
implementada (`simulate_hypotheses` + `evaluate_virtual_sensor`/
`evaluate_sensors`). `run_scenario` (F05) passou a expor também os estados das
ligações (`status`), chave aditiva.
