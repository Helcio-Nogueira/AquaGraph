# Relógio e replay persistente local — TNET3-04 / PND-017

O backend PostgreSQL foi implementado sobre o núcleo abaixo: importação,
liberação transacional, views restritas, fila, worker e agendador explícitos.
Consulte [persistência e comandos](../persistence/REPLAY-POSTGRES.md).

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

**ReplayClock isoladamente não é persistência.** O novo módulo `postgres.py`
usa o estado autoritativo do banco; `service.py` agenda e processa a fila sem
depender de navegador. O esquema aplicado e suas permissões estão documentados
em contracts/replay-temporal.md. O CLI `tools/replay_db.py` inicia o serviço
explicitamente, com o fator da própria reprodução (60 padrão ou 120) e cadência-alvo
de 1 s compensada pelo custo de SQL.

**Velocidade e avaliação agendada (DEC-028/DEC-029, provisórias).** No PostgreSQL,
a reprodução pode ser criada a 30 s por hora simulada (fator 120) ou 60 s (padrão);
`ReplayClock` permanece no fator 60 como núcleo de referência. `serve` aceita um
`risk_monitor` opcional (`src/services/risk_monitor.py`): após liberar, avalia 1
amostra pendente por ciclo (lote configurável) e grava pela função do worker; falha de avaliação é
contada em `assessment_errors` sem impedir a liberação. Sem `risk_monitor`, as
estatísticas e o comportamento são os anteriores. Lançador: `tools/demo_ao_vivo.py`.

Trata-se de backend local de desenvolvimento, sem implantação externa ou telemetria
real. A Tela 1 acompanha a reprodução ao vivo só por consulta (TAV-05), sem controlar o relógio. CA-019 foi verificado no limite backend; o E2E das
telas e disponibilidade contínua permanecem fora desta evidência.
