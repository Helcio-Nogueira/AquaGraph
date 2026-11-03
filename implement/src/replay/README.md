# Núcleo do relógio — TNET3-04

`clock.ReplayClock` é um valor imutável, com tempo injetado nas operações.
Segue DEC-017: **1 hora simulada = 60 segundos reais**; consulta planejada a
cada segundo. Não usa sleeps/relógio global e não executa WNTR.

- Parâmetros explícitos, só por nome: `acceleration` (padrão 60,
  `ACELERACAO_PADRAO`) e `sample_step_s` (padrão 3600, `PASSO_AMOSTRA_S_PADRAO`),
  vindos da execução (DEC-041, item 2). O período real de cada amostra é
  `periodo_real = sample_step_s / acceleration` (60 s), em segundos inteiros;
  outro valor é recusado.

- start(now) libera amostra 0; o estado anterior permanece inalterado.
- tick(now) retorna novo estado e índices contíguos recém-liberados; repetir
  o tick não duplica índices. Cada 60 s ativos libera uma hora simulada.
- pause(now) processa o instante devido e congela a contagem.
- resume(now) conserva a fração do minuto, excluindo o tempo pausado.
- require_released(index) rejeita índice futuro/inválido, sem avançar tempo.
- A última amostra conclui a reprodução; reinício exige outro objeto/ID.
- Horário sem timezone ou retrocesso do relógio são rejeitados.
- falhar(now, motivo): `pendente`/`executando`/`pausada` → `falhou`, com o
  motivo em `erro` (DEC-041, item 4). encerrar(now): os mesmos → `encerrada`
  (v2; decisão do operador, não falha; `erro` vazio). As duas não liberam
  amostras nem mexem em cursor, tempo ativo ou `last_real_at`; exigem timezone,
  mas aceitam um relógio real que recuou (não consomem tempo). Estados
  terminais (`concluida`, `encerrada`, `falhou`) não mudam mais.
- ReplayClock.reidratar(replay_id, preparation_id, sample_count, *, state,
  cursor, active_elapsed, last_real_at, acceleration, sample_step_s, erro)
  reconstrói o valor a partir de `replay_runs`. Aceita só o que as operações
  acima produzem: `-1 <= cursor < sample_count`; `pendente` com cursor −1, sem
  tempo ativo nem `last_real_at`; `executando`/`pausada` antes da última
  amostra; `concluida` na última; `encerrada`/`falhou` antes dela; cursor
  igual a `min(active_elapsed // periodo_real, sample_count - 1)`;
  `last_real_at` com timezone a partir do início; `erro` só em `falhou`.
  O resto é recusado com `ValueError`, sem correção silenciosa.

`test_replay_clock.py` (6 testes, sem edição) cobre limites 59/60 s, atraso,
idempotência, consulta futura, pausa/retomada, retrocesso e término.
`test_replay_clock_persistencia.py` cobre os parâmetros explícitos, a
reidratação de cada um dos 6 estados (igual ao original e com o mesmo
comportamento depois) e as transições terminais. Para 169 amostras, a última
vence em 168 minutos reais porque a primeira é disponibilizada no início.

**Não é replay operacional.** Estado em memória não fornece persistência,
transação, autorização de banco, cursor compartilhado ou agendamento. O esquema
PostgreSQL foi aplicado pela revisão `0001_replay_temporal` (TNET3-07) e a base
fixa é importada pela TNET3-08 (abaixo), mas o relógio ainda não usa o banco:
gravar e ler `replay_runs`, `replay_releases` e `replay_transitions` na mesma
transação é o `ReplayService` (TNET3-09). Não foi comprovado CA-019 integral.

# Preparação validada — TNET3-08

`preparacao.carregar_preparacao(diretorio)` valida um diretório de preparação
(`data/prepared/net3/reference-v1` e os gravados por `src/simulation/preparation.py`)
e devolve uma `PreparacaoValidada` com o cabeçalho, o manifesto e as linhas, lidas
dos mesmos bytes cujo hash foi conferido. Só biblioteca padrão; nunca escreve.

- Exige `status = "passed"`, `contract_version = 1`, `source = "simulado"`,
  `temporal_origin = "demonstracao_sintetica"`, semente nula e passo de 3600 s.
- Confere o SHA-256 de cada arquivo listado em `manifest["files"]` e o hash da
  rede (cenário, proveniência do `.inp` e `input_sha256_after`).
- Confere cabeçalhos, índices `0..n-1` contíguos, instantes, tipos WNTR, valores
  finitos, bomba sem velocidade e as contagens do manifesto (169/97/119/16.393/20.111
  em `reference-v1`).
- `manifest_sha256` = SHA-256 dos bytes LF do manifesto, com CRLF→LF em memória:
  `331762ce…` em qualquer checkout (DEC-041, item 5). O arquivo não é regravado.
- Recusa com `PreparacaoInvalida` (motivo na mensagem); a reimportação é recusada
  pelos repositórios com `PreparacaoJaRegistrada` (CA-040).

A importação no PostgreSQL é `src/persistence/postgres/replay.py` e
`tools/importar_preparacao.py` (ver `src/persistence/README.md`).
