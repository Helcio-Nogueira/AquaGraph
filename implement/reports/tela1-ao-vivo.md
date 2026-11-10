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
  pelo papel leitor e grava pela função do worker (até 2 amostras por ciclo).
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

Suíte completa, executada uma vez sobre o código final (`4b04189`):

```text
# Raiz da worktree
PYTHONPATH=implement AQUAGRAPH_POSTGRES_TESTS=1 ./.venv/Scripts/python.exe -B -m unittest discover -s implement/tests -p "test_*.py" -v
Ran 145 tests in 305.293s
OK
```

Os 145 testes são os 118 da base mais os 27 novos, sem falhas, erros ou testes
ignorados. Log: `implement/reports/tela1-ao-vivo-tests.log`. A suíte da base levava
cerca de 13 min; a queda para cerca de 5 min acompanha a consulta de snapshot mais
rápida usada pelos AppTests. Essa relação é provável, mas não foi medida à parte.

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
- A avaliação roda no mesmo processo e laço do `serve`. Lotes de até 2 amostras
  mantêm o ciclo perto de 1 s; a primeira leitura do traçado pelo WNTR (cerca de 6 s)
  é feita antes do início no lançador, mas não no `replay_db.py serve`.
- As migrações 004/005 estão aplicadas no PostgreSQL de desenvolvimento
  compartilhado. Uma worktree sem esses arquivos continua funcionando (assinaturas e
  views preservadas), mas `tools/verify_replay_postgres.py` dessa worktree acusaria
  divergência na lista de migrações.
- A Tela 1 ainda não acompanha ao vivo nem mostra as avaliações (TAV-05). Hoje é
  preciso escolher a reprodução e usar "Atualizar consulta".
- O núcleo isolado `ReplayClock` continua no fator 60.
- Backend local de desenvolvimento: sem serviço instalado, implantação externa ou
  telemetria real.
