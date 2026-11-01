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
transação, autorização de banco, cursor compartilhado ou agendamento. O desenho
PostgreSQL está registrado em contracts/replay-temporal.md, mas não foi aplicado.
Não foi comprovado CA-019 integral. Ter a instância de desenvolvimento preparada
não é evidência de que o replay já utilize esse banco.
