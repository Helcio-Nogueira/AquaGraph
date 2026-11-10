# Entrega — Tela 1 ao vivo e avaliação agendada de riscos

Data: 2026-11-10. Branch `feature/tela1-ao-vivo` (worktree `wt/tela1-ao-vivo`),
base `origin/main` @ `9e54a84` mais o commit do plano (`bfcfe2b`). Plano:
`docs/plano-feedback-po-2026-11-10.md`. Decisões novas: DEC-028 e DEC-029,
provisórias, aguardando ratificação do PO.

## Backend (TAV-01 a TAV-04)

### Tarefas

- **TAV-01 — velocidade do replay** (`b963183`). Migração
  `004_replay_speed.sql`: `acceleration IN (60,120)`; `aq_api.transition` usa o
  fator da própria reprodução em aritmética inteira (período 60.000.000 µs para
  60 s/h, idêntico à 001; 30.000.000 µs para 30 s/h); sobrecarga
  `create_replay(id, preparação, seconds_per_hour)` aceitando só 30 ou 60, com
  EXECUTE apenas do `aquagraph_worker`; coluna `seconds_per_hour` em
  `aq_operational.runs`. `ReplayWorker.create(..., seconds_per_hour=None)` e
  `tools/replay_db.py create ... --segundos-por-hora {30,60}`.
- **TAV-02 — avaliação agendada** (`343e7eb`). Migração
  `005_risk_assessments.sql`: tabela append-only `aq_private.risk_assessments`
  (PK reprodução/amostra/modelo, FK para a liberação), função
  `aq_api.record_risk_assessment` do worker (só amostra liberada, idempotente,
  primeira avaliação prevalece, marca `analyzed_at`) e views do leitor
  `aq_operational.risk_assessments` e `risk_pending`, limitadas às amostras
  liberadas. `src/services/risk_monitor.py`: `assess()` pura e `RiskMonitor`, que lê
  pelo papel leitor e grava pela função do worker (lote de 1 amostra por ciclo após
  a revisão; era 2).
  `serve(..., risk_monitor=None)` mantém o comportamento anterior; com monitor,
  avalia depois da liberação e conta falhas em `assessment_errors`. CLI
  `serve --replay-id <id> --avaliar-riscos [--dataset-id <id>]`.
  `NetworkQueryService.snapshot` ganhou `sample_index` (amostra liberada
  específica; índice futuro devolve `sample` nulo e listas vazias) e os métodos
  `risk_pending` e `risk_assessments`.
- **TAV-03 — níveis e conteúdo** (`343e7eb`). Modelo
  `risco-operacional-limiar-v1`, heurística declarada. Nível sobre a maior queda de
  pressão de junção em relação à média das amostras liberadas, reaproveitando
  `attention_service.pressure_attention`: `monitorar` (< 10 mca), `atencao`
  (10 a < 20), `acionar_equipe` (≥ 20); `indisponivel` com menos de 2 amostras. O
  payload traz amostra e instante simulado, nível, motivo, recomendação, ponto
  (nó, queda, pressão, média, trechos candidatos, área de busca), limiares, as 5
  primeiras prioridades F07 v2 (categoria, incerteza e recomendação), as 5
  primeiras da fila RF experimental sintética (ou `indisponivel` com motivo, sem
  falhar) e as limitações.
- **TAV-04 — lançador** (`5ccd2d7`, ajustes em `4b04189`).
  `tools/demo_ao_vivo.py`: importa preparação e mocks (idempotente), cria
  `net3-ao-vivo-<AAAAMMDD-HHMMSS>` (padrão 30 s/h, `--segundos-por-hora 60`
  opcional), inicia, roda `serve` com avaliação até Ctrl+C (`--sem-avaliacao`
  desliga) e pausa a reprodução ao sair, inclusive em erro inesperado. Imprime
  cada avaliação gravada e o comando para abrir a Tela 1.

### Evidências

**Migrações no `aquagraph_dev`** (em `implement`):

```text
..\.venv\Scripts\python.exe -B tools/replay_db.py apply
{"schema_version": 5, "already_applied": false, "sha256": "59eb1315…b298"}
# reaplicação: "already_applied": true
```

Antes de aplicar, as duas migrações rodaram dentro de uma transação revertida, com
o worker criando reproduções de 30 e 60 s/h e o leitor consultando as views. Depois
do rollback, o banco continuava no schema 3.

**Prova com relógio real, sem instante injetado** (lançador, 70 ciclos):

```text
..\.venv\Scripts\python.exe -B tools/demo_ao_vivo.py --iteracoes 70
Reprodução net3-ao-vivo-20261110-112159 executando: 1 hora simulada a cada 30 s reais.
[avaliação] amostra 0 · 2026-11-01T00:00:00+00:00 · Avaliação indisponível
[avaliação] amostra 1 · 2026-11-01T01:00:00+00:00 · Monitorar · nó 50 · queda 0.2 mca
[avaliação] amostra 2 · 2026-11-01T02:00:00+00:00 · Monitorar · nó 50 · queda 0.4 mca
service_stats: polls 70, processed 36, failed_jobs 0, transient_errors 0, assessed 3, assessment_errors 0
final_state: pausada, cursor 2
```

Leitura posterior pelo papel leitor: amostra 1 disponível em +30,106 s e amostra 2
em +61,128 s após a amostra 0; avaliações gravadas em +0,8 s, +32,5 s e +61,8 s. A
reprodução `net3-ao-vivo-20261110-112159` ficou pausada no banco de desenvolvimento.

**Série Net3 completa** (teste
`test_serie_net3_completa_avaliada_sem_falhas_e_distribuicao_dos_niveis`: 169
avaliações gravadas pelo monitor real, sem falhas):

```text
TAV03_NET3_LEVELS {"levels": {"indisponivel": 1, "monitorar": 90, "acionar_equipe": 5, "atencao": 73},
 "evaluated": 168, "max_drop_mca": 23.808, "top_samples": [[23.81, 15, "10"], [22.47, 16, "10"],
 [22.45, 5, "61"], [21.32, 17, "10"], [20.18, 18, "10"]]}
```

A queda passa de 10 mca em 78 das 168 amostras comparáveis e de 20 mca em 5,
como indicava o plano. A série não tem vazamento injetado: são variações de
operação normal.

**Desempenho do snapshot.** No banco de desenvolvimento, com 264 reproduções, a
consulta anterior de `snapshot` (junção com a CTE da última amostra) levava de 6,6 a
7,1 s. Com predicados constantes por reprodução e índice, a mesma resposta (igualdade
conferida) sai em cerca de 0,16 s. O caminho sem índice continua devolvendo a última
amostra liberada, numa única consulta.

### Testes

Novos arquivos (27 testes):

- `tests/test_replay_speed_postgres.py` (4, PostgreSQL): a 30 s/h, amostra 1 aos
  30 s e 2 aos 60 s (`available_at` = instante injetado), pausa/retomada e
  conclusão; a 60 s/h, comportamento inalterado com e sem parâmetro; valores 45, 0,
  -30, 120 e 3600 recusados pelo banco, assim como `acceleration=90` pela
  constraint; só o worker cria com velocidade.
- `tests/test_risk_monitor.py` (12, sem banco, snapshots sintéticos identificados):
  níveis nos três limiares (9,999 / 10 / 19,999 / 20), payload completo, RF
  indisponível sem derrubar a avaliação, RF versionado real identificado como
  sintético, falta de base ou de dataset, lote por ciclo, falha isolada e abandono
  após tentativas, falha de exibição não conta como falha, `serve` com monitor e
  com monitor que falha (liberação continua), estatísticas sem monitor inalteradas.
- `tests/test_tela1_ao_vivo_postgres.py` (6, PostgreSQL): gravação idempotente,
  `analyzed_at`, divergência preservando a primeira, recusa de amostra futura e de
  payload incoerente, append-only; a view do leitor não mostra avaliação de amostra
  não liberada (estado inconsistente fabricado em transação revertida) e os papéis
  ficam restritos; snapshot de amostra específica e futura; `serve` com avaliação
  grava uma avaliação por amostra liberada sem duplicar; falha de gravação não
  impede a liberação; série completa.
- `tests/test_demo_ao_vivo.py` (2 sem banco e 3 com PostgreSQL): ID padrão,
  argumentos inválidos recusados antes do banco, lançador cria a 30 s/h, avalia a
  amostra 0 e pausa, pausa em erro do serviço, modo sem avaliação.

Execução focada durante o desenvolvimento (raiz da worktree, PowerShell, com
`PYTHONPATH=implement` e `AQUAGRAPH_POSTGRES_TESTS=1`): 29 testes novos e de
serviço, `Ran 29 tests in 113.911s — OK`; testes existentes de replay, integração e
relógio após a mudança do snapshot, `Ran 35 tests in 125.037s — OK`; árvore
preparada do commit TAV-01 isolada (`git checkout-index`), `Ran 28 tests in
39.186s — OK`; após os ajustes de robustez, `Ran 21 tests in 15.671s — OK`.

Suíte completa da entrega de backend, executada uma vez sobre `4b04189`:
`Ran 145 tests in 305.293s — OK` (os 118 da base mais os 27 novos, sem falhas,
erros ou testes ignorados), no banco de desenvolvimento compartilhado. O log
versionado `implement/reports/tela1-ao-vivo-tests.log` foi substituído pela
execução final, depois da TAV-05 e das correções (seção "Suíte completa final").
A duração depende da carga no banco compartilhado e não é comparável entre
execuções; o revisor mediu 598 s sob carga.

### Limitações

- Os níveis são heurísticos e os limiares (10 e 20 mca) não são calibrados. Não há
  detecção F10 nem vazamento confirmado. A série Net3 não tem vazamento injetado:
  os níveis refletem demanda e manobras de bombas e reservatórios.
- O agendador existente só enfileira um tick quando `last_real_at` tem pelo menos
  1 s. Com o ciclo de 1 s, os ticks saem a cada 1 a 2 s (36 ticks em 70 ciclos na
  prova). A 30 s/h, a liberação pode atrasar até cerca de 2 s; nunca adianta
  (observado: +0,106 s e +1,128 s). Essa regra da DEC-017 não foi alterada.
- `risk_pending` usa `analyzed_at`, marcado pela primeira avaliação de qualquer
  modelo. Com um único modelo nesta etapa, pendente equivale a "sem avaliação". Um
  segundo modelo exigiria pendência por modelo.
- A avaliação roda no mesmo processo e laço do `serve` e soma seu tempo ao ciclo.
  Medido em 10/11/2026 no banco de desenvolvimento: 0,53 a 0,87 s por amostra
  (mediana 0,60 s; 21 amostras, `RiskMonitor.run_once` com lote 1). O revisor mediu
  0,76 a 1,05 s por amostra, 1,28 s por amostra na série completa e 1,6 a 2,6 s por
  ciclo com 2 pendentes. Por isso o lote padrão passou a 1 amostra por ciclo
  (`fb2c91c`). Na prova do lançador com a Tela 1 aberta, 220 ciclos levaram 249 s
  (1,13 s por ciclo), com 9 avaliações. A primeira leitura do
  traçado pelo WNTR (cerca de 6 s) é feita antes do início no lançador, mas não no
  `replay_db.py serve`.
- As migrações 004/005 estão aplicadas no PostgreSQL de desenvolvimento
  compartilhado. Uma worktree sem esses arquivos continua funcionando (assinaturas e
  views preservadas), mas `tools/verify_replay_postgres.py` dessa worktree acusaria
  divergência na lista de migrações.
- O núcleo isolado `ReplayClock` continua no fator 60.
- Backend local de desenvolvimento: sem serviço instalado, implantação externa ou
  telemetria real.

## Interface (TAV-05)

### Tarefas

- **Acompanhar ao vivo** (`04190fb`): a chave "Acompanhar ao vivo" (`live_follow`)
  vem ligada quando a reprodução escolhida está `executando`. O fragmento
  `st.fragment(run_every=2)` de `src/ui/live_monitor.py` consulta só
  `NetworkQueryService.run_status` (papel leitor). Com amostra nova ou mudança de
  estado, chama `st.rerun()` da página inteira. Cada execução completa também confere
  o cursor antes de usar o snapshot. Com a chave desligada, vale "Atualizar consulta".
  Ao pausar ou concluir, as consultas automáticas param e a tela informa. A origem
  fixada da Tela 2 não muda. **Correção:** a primeira versão afirmava preservar
  trecho, camada F07 e chave na ida e volta da Tela 2, mas a revisão provou no
  navegador que não preservava. Corrigido na segunda rodada (ver "Revisão da TAV-05").
- **Reprodução padrão:** a `executando` com atividade recente do worker
  (`last_real_at` nos últimos 30 s), a iniciada por último; senão
  `net3-integracao-mocks-v1`; senão nenhuma. Valor já presente na sessão prevalece.
  A regra antiga (só `started_at`) escolhia reprodução sem serviço.
- **Cabeçalho:** um único selo de estado. Ao vivo: verde "Ao vivo · 1 h simulada a
  cada N s" (N de `runs.seconds_per_hour`), ou âmbar "serviço de reprodução parado?"
  sem amostra nova além do esperado. Chave desligada: "Reprodução em execução ·
  acompanhamento ao vivo desligado". Fora de execução: estado com acento. Ao lado da
  chave, o tempo desde a última liberação (relógio do servidor) e a próxima apenas
  estimada ("o agendador pode atrasar cerca de 2 s").
- **Ficha rápida:** os valores acompanham o snapshot. O gráfico "Evolução nas amostras
  liberadas" mostra vazão do trecho e pressões das duas pontas nas últimas 24 amostras
  até o instante exibido (`pipe_history`). O eixo de datas foi corrigido em `2da42ed`.
- **Painel "Situações mais críticas · avaliação agendada"** (`src/ui/risk_panel.py`),
  acima do ponto de atenção, lido de `risk_overview` (avaliação da amostra exibida ou a
  mais recente até ela):
  - faixa do nível com cor semântica, motivo, recomendação, instante simulado e da
    execução agendada;
  - lista operacional (nó e área) com "Ver no mapa · trecho X";
  - listas preventivas separadas (top 5 F07 heurística e top 5 RF experimental, cada
    uma com rótulo);
  - histórico em faixa colorida e limitações em expander;
  - sem avaliação gravada, explica como iniciar (`tools/demo_ao_vivo.py`).

  Falha de consulta degrada só o painel ou o acompanhamento. Cores por nível são
  mapeamento de apresentação; limiares e textos vêm do payload. O CSS novo está em
  `theme.py`.

### Evidências

**AppTest com PostgreSQL** (`tests/test_tela1_ao_vivo_ui.py`, 11 testes; 3 sem banco):
- reprodução executando vira padrão com a chave ligada e o selo de 30 s;
- após `transition` com instante injetado, a execução seguinte mostra a amostra 1 sem
  clicar, com o mesmo trecho e a ficha com a vazão da amostra 1; com a chave
  desligada, a amostra 2 só aparece em "Atualizar consulta"; a tela não altera o
  estado da reprodução;
- a pausa interrompe o acompanhamento;
- o painel mostra o nível gravado da amostra 5 ("Acionar equipe técnica", nó 61), o
  histórico de 6 amostras, as listas preventivas rotuladas, e "Ver no mapa" seleciona
  e destaca o trecho;
- sem avaliação, o painel orienta o lançador;
- falha de `risk_overview`/`run_status` degrada só o painel e o acompanhamento;
- ida e volta da Tela 2 mantém a origem na amostra 0, enquanto a Tela 1 avança para
  a 1;
- a evolução do trecho não inclui amostra futura e confere com o leitor.

Regressão da UI existente: `test_mock_integration`, `test_scenario_from_monitoring`,
`test_schematic_map` e os novos, `Ran 45 tests in 231.486s — OK`. Uma execução
anterior falhou só por eu ter editado módulos durante a própria execução (módulo
antigo em cache sem `render_for`); repetida com o código final, passou.

**Navegador real** (Google Chrome instalado, modo headless, via DevTools Protocol com o pacote
`websockets` já instalado no venv; script de verificação fora do repositório, sem
dependência nova). O lançador rodou com `tools/demo_ao_vivo.py --iteracoes 220`
(reprodução `net3-ao-vivo-20261110-115138`, 30 s/h) e o Streamlit em
`127.0.0.1:8510`. Uma única página, sem recarregar nem clicar, foi lida três vezes
com 35 s de intervalo:

```text
11:54:13 amostra 4 · selo "Ao vivo · 1 h simulada a cada 30 s" · Monitorar · 01/11/2026 04:00 UTC
         "Última amostra liberada há 25 s · próxima em ~5 s (estimativa; o agendador pode atrasar cerca de 2 s)"
11:54:49 amostra 5 · Acionar equipe técnica · 01/11/2026 05:00 UTC · "há 30 s · próxima a qualquer instante"
11:55:24 amostra 7 · Atenção do operador · 01/11/2026 07:00 UTC · "há 4 s · próxima em ~26 s"
```

A captura da segunda leitura mostrou cabeçalho, painel (faixa vermelha "Acionar
equipe técnica", nó 61, trechos 329 e 333, faixa 0–5), ponto de atenção, mapa e ficha
com o gráfico de evolução. A captura revelou rótulos do eixo do gráfico sobrepostos,
corrigidos em `2da42ed`. Ao fim: o Streamlit foi encerrado; o lançador terminou
sozinho (220 ciclos, 120 ticks, 9 avaliações, 0 falhas) e pausou a reprodução no
cursor 8.

Recaptura depois da correção do eixo (reprodução `net3-ao-vivo-20261110-121235`,
`--iteracoes 110`): ticks "01/11 00h … 01/11 03h" legíveis na ficha. Como o lançador
já tinha terminado e pausado, a mesma página mostrou o estado parado:
"Monitoramento Operacional · reprodução pausada" e "Reprodução pausada:
acompanhamento ao vivo parado, sem novas consultas automáticas". Streamlit encerrado;
reprodução pausada no cursor 3.

### Limitações

- A tela consulta o banco a cada ~2 s por sessão aberta (cerca de 0,2 a 0,4 s por
  consulta no banco de desenvolvimento). Não houve teste de carga com várias sessões.
- AppTest não dispara o temporizador do fragmento nem reproduz o estado dos widgets
  no navegador. Os testes provam a execução seguinte e o caminho do fragmento
  (`st.rerun`); a persistência dos widgets e o disparo automático foram provados no
  navegador (Playwright).
- A estimativa da próxima amostra ignora pausas anteriores e o atraso do agendador.
- Sem inspeção de acessibilidade formal. Os níveis têm rótulo textual além da cor, e
  a faixa de histórico traz `title`/`aria-label`.

## Revisão da TAV-05 (`44809ee..89a8eb4`, reprovada) e correções

A revisão independente reprovou a primeira versão. As correções estão em `c5c25f2` (código e testes) e neste commit de documentação.
Evidência de navegador com Playwright 1.65.0 do venv de verificação do revisor
(`chromium.launch(channel="chrome")`, Google Chrome instalado, headless), fora do
repositório e sem dependência nova. Lançador `tools/demo_ao_vivo.py` (30 s/h) e
Streamlit em `127.0.0.1:8510`.

1. **Bloqueante: estado perdido na ida e volta da Tela 2.** Causa: widget não
   desenhado numa execução perde o valor; a reatribuição antiga
   (`st.session_state[k] = st.session_state[k]`) não marcava o valor para o
   navegador, que recriava o widget no padrão (índice 0 ou desligado). A recarga ao
   vivo seguinte enviava esse padrão e trocava reprodução, chave e camada. Correção:
   `persist_state="page"` nos widgets da Tela 1 (reprodução, dataset, chave ao vivo,
   camada F07, lista de trechos, filtros e seleções F07/RF). Os expanders da Tela 1
   passaram a `ui_state.tracked_expander` (estado no servidor mais cópia-sombra), e
   `preserve_widgets` saiu. Antes de alterar o app, um app mínimo no navegador
   confirmou: widget comum perde o valor após esconder e voltar; `persist_state="page"`
   e a sombra preservam; expander comum fecha e expander com estado continua aberto.
   **Prova no app real:** reprodução `net3-ao-vivo-20261110-133306`, ao vivo, camada
   F07 ligada e expanders "Opções técnicas" e "Valores da ficha em tabela" abertos. Em
   6 idas e voltas à Tela 2, reprodução, dataset, chave, camada e os dois expanders
   ficaram corretos logo ao voltar e de novo 6 s depois, após as consultas do
   fragmento (6/6), enquanto as amostras avançavam de 5 para 18. A primeira rodada,
   sem a sombra dos expanders, também deu 6/6 para reprodução, chave e camada, mas os
   expanders voltavam fechados; a sombra corrigiu isso.
2. **Expanders fechavam na recarga ao vivo.** Com `key` e `on_change`, o estado aberto
   fica no servidor. No navegador, "Valores da ficha em tabela" aberto continuou aberto
   depois das recargas das amostras 3→4→5 e em cada uma das 6 voltas da Tela 2, todas
   após recargas ao vivo.
3. **Painel uma amostra atrás.** `run_status` passou a trazer `latest_assessed`; o
   fragmento recarrega quando sai avaliação mais nova que a exibida. No navegador, o
   painel ficou no máximo 0,28 s atrás da amostra exibida (antes, um ciclo inteiro).
4. **"Ao vivo" para reprodução sem serviço.** `run_status.stalled` é verdadeiro quando
   não sai amostra nova por mais que segundos por hora + 15 s; selo âmbar e aviso.
   Padrão por atividade recente. Testes de UI não deixam mais reprodução "futura":
   começam no instante atual e o tearDown encerra. **Prova:** com a página aberta, o
   lançador foi encerrado à força, sem pausar. Em 20 s o selo virou "Ao vivo · sem
   amostra nova — serviço de reprodução parado?" e o aviso "Sem amostra nova há 47 s
   (esperada a cada 30 s)…". Uma sessão nova abriu em `net3-integracao-mocks-v1`, não
   na reprodução parada, que depois foi pausada (`control pause`, cursor 22).
5. **Contrato e spec:** `contracts/integracao-mocks.md` e
   `docs/specs/F03-inspecao-trecho/spec.md` descrevem os dois modos: chave ligada, o
   snapshot segue o cursor; desligada, comportamento antigo.
6. **Selo redundante:** um único selo coerente com o estado e com a chave.
7. **Cabeçalho piscando:** o cabeçalho só é redesenhado depois do snapshot. No
   navegador, 0 quadros com "indisponível" em 2 × 40 s de amostragem a cada 0,25 s,
   cobrindo recargas.
8. **Mensagens por estado:** pausada (comando `resume`), concluída, falhou (criar
   outra reprodução), pendente (comando `start`), com acento.
12. **Tempos:** 0,53 a 0,87 s por avaliação nesta branch e até 1,28 a 2 s sob carga na
    revisão, com a ressalva de que esse tempo pode atrasar a liberação seguinte.
13. **Caminho do fragmento testado:** `poll_decision` (unitário) e AppTest em que a
    verificação da execução completa é cega e o fragmento dispara `st.rerun`, que
    carrega a amostra nova.

Itens visuais 9 a 11 do revisor ficam para a TUI-02, como combinado.

**Testes desta rodada.** Unitários de `test_tela1_ao_vivo_ui.py` (5 sem banco, entre eles
`poll_decision`, padrão por atividade, selo e mensagens por estado). Afetados com
PostgreSQL sobre o código de `c5c25f2`: `test_tela1_ao_vivo_ui` (16, dos quais 11 com banco), `test_mock_integration`,
`test_scenario_from_monitoring`, `test_schematic_map` e `test_replay_service`, `Ran 54
tests in 280.384s — OK`. **Suíte completa não concluída:** a execução única sobre
`d75cd59` foi interrompida pelo ambiente por falta de memória no sistema, depois de 85
testes aprovados e nenhuma falha ou erro, durante `test_replay_postgres`. Não foi repetida
nesta entrega. O log versionado continua o da execução completa anterior (164 OK sobre
`2da42ed`); o log parcial ficou fora do repositório.

## Correções da revisão independente (backend `bfcfe2b..4b04189`)

1. **Importante, dataset explícito inexistente** (`fb2c91c`): `serve --avaliar-riscos
   --dataset-id` recusa ID não visível na reprodução (`check_dataset`, saída 2). Na
   avaliação, sem registro cadastral visível, `priorities_f07` e `experiment_rf` ficam
   `indisponivel` com motivo, em vez de um ranking de 117 trechos sem cadastro gravado
   para sempre. Testes: unitário (sem cadastro e só com conflito) e PostgreSQL (CLI
   recusa com saída 2 e nada é gravado; pela API, avaliações sem listas preventivas).
2. **Ctrl+C perdia as estatísticas** (`5aa30ae`): `serve(..., stats=dict)` preenche o
   dicionário do chamador. O lançador guarda as estatísticas com `interrupted: true`,
   e o CLI `serve` também as devolve. Testes unitário e PostgreSQL.
3. **Pausa que falha mascarava o erro** (`5aa30ae`): a reserva é protegida, o erro
   original propaga e o lançador imprime `tools/replay_db.py control <id> pause`.
   Teste PostgreSQL com pausa e leitura falhando.
4. **Lote de 2 versus ciclo de 1 s** (`fb2c91c` e este relatório): lote padrão 1 e
   números medidos acima.
5. **"Suíte da base ~13 min" sem fonte:** frase retirada. O número vinha da
   instrução da tarefa e não foi medido nesta branch.
6. **Documentação desatualizada:** adendo 1.1 do contrato (papéis worker/leitor),
   `README.md` raiz (30 s/h e lançador), `implement/src/replay/README.md` (fator da
   reprodução, lote 1), `docs/implantacao.md` (fator 60/120 e `analyzed_at`).
7. **Arredondamento** (`fb2c91c`): queda truncada em 2 casas no motivo, no painel e
   no aviso do lançador (9,996 aparece 9,99, "abaixo de 10 mca"). Sem junção abaixo
   da média, o motivo diz "Nenhuma junção abaixo da média". Testes unitários. O
   `model_id` não mudou: só o texto mudou, e o nível é o mesmo.

## Suíte completa final

Executada uma vez sobre o código final (`2da42ed`), raiz da worktree, PostgreSQL de
desenvolvimento compartilhado:

```text
PYTHONPATH=implement AQUAGRAPH_POSTGRES_TESTS=1 ./.venv/Scripts/python.exe -B -m unittest discover -s implement/tests -p "test_*.py" -v
Ran 164 tests in 466.715s
OK
```

São 164 testes: 145 da entrega de backend, 11 da TAV-05 e 8 das correções da revisão.
Nenhum falhou, deu erro ou foi ignorado. Log: `implement/reports/tela1-ao-vivo-tests.log`.
