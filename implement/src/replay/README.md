# Núcleo do relógio — TNET3-04 (parcial)

`clock.ReplayClock` é um valor imutável, com tempo injetado nas operações.
Segue DEC-017: **1 hora simulada = 60 segundos reais**; consulta planejada a
cada segundo. Não usa sleeps/relógio global e não executa WNTR.

- start(now) libera amostra 0; o estado anterior permanece inalterado.
- tick(now) retorna novo estado e índices contíguos recém-liberados; repetir
  o tick não duplica índices. Cada 60 s ativos libera uma hora simulada.
- pause(now) processa o instante devido e congela a contagem.
- resume(now) conserva a fração do minuto, excluindo o tempo pausado.
- require_released(index) rejeita índice futuro/inválido, sem avançar tempo.
- A última amostra conclui a reprodução; reinício exige outro objeto/ID.
- Horário sem timezone ou retrocesso do relógio são rejeitados.

Os 6 testes cobrem limites 59/60 s, atraso, idempotência, consulta futura,
pausa/retomada, retrocesso e término. Para 169 amostras, a última vence em
168 minutos reais porque a primeira é disponibilizada no início.

**Não é replay operacional.** Estado em memória não fornece persistência,
transação, autorização de banco, cursor compartilhado ou agendamento. O esquema
PostgreSQL foi aplicado pela revisão `0001_replay_temporal` (TNET3-07) e a base
fixa é importada pela TNET3-08 (abaixo), mas o relógio ainda não usa o banco
(TNET3-09). Não foi comprovado CA-019 integral.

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
