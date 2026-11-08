# Entrega — Tela 2: Simulação e Testes de Rede (Fase 2, F05)

Data: 2026-11-08. Branch `feature/f05-tela2-simulacao` (worktree própria),
empilhada sobre `feature/tela1-refinamento-visual`. Decisão: DEC-024 (provisória).

## Tarefas

- **T05-08** — “Simular intervenção a partir deste instante” na ficha da Tela 1
  captura cópia imutável do snapshot liberado e abre a Tela 2 com trecho,
  amostra e instante fixados.
- **T05-09** — execução pareada desde t=0 (spec §4.2): verificação de hash,
  passo de 3600 s, pré-origem idêntica e reprodução da amostra liberada
  (tolerância 0,001 mca / 0,001 L/s; observado 0,0000 mca / 0,0000 L/s no
  navegador e ≤ 3e-5 L/s nos testes); pré-origem com tolerância 0,01 (ruído de
  convergência do vazamento ≤ 3,7e-3 L/s); estado na origem registrado.
- **T05-10** — bomba 10 ligada/desligada a partir da origem, com precedência
  sobre os controles por horário posteriores; bomba 335 listada e bloqueada
  (controles por nível); vazamento hipotético de 1–100 L/s no ponto médio do trecho.
- **T05-11** — ΔP = P_alt − P_ref (mca) por nó e ΔQ = Q_alt − Q_ref (L/s) por
  ligação; cartões referência × alternativa, métricas, mapa de ΔP, tabelas por
  |Δ| e curvas no horizonte (0–24 h); “Resultado Pendente de Execução” antes de executar.
- **T05-12 / CA-020** — `implement/tests/test_scenario_from_monitoring.py`.

## Evidências

```text
$env:PYTHONPATH = "implement"; $env:AQUAGRAPH_POSTGRES_TESTS = "1"
.\.venv\Scripts\python.exe -B -m unittest discover -s implement/tests -p "test_*.py" -v
Ran 85 tests in 182.299s
OK
```

(Última execução, após o merge do ajuste do seletor de dataset da Fase 1;
a anterior registrou 84 testes OK.)

Log: `implement/reports/f05-tela2-simulacao-tests.log` (71 da Fase 1 + 13 novos),
reexecutado após as correções da revisão (execução anterior: 80 testes OK).

Navegador (Chrome, reprodução `net3-integracao-mocks-v1` em execução):
amostra 20 → bomba 10 ligada: ΔQ no trecho 101 = +208,94 L/s, verificação
de reprodução e pré-origem “Verificada”; amostra 25 → vazamento de 10 L/s no
trecho 101: ΔQ montante +4,78 L/s, maior queda −0,37 mca no nó 10. “Voltar ao
monitoramento” manteve o trecho 101 e os valores do snapshot da amostra 25.

## Revisão independente e correções (2026-11-08)

Um revisor independente (subagente, somente leitura) apontou e esta branch
corrigiu: vazamento em trecho operado por controle (330) passava com resultado
espúrio → recusado (controle/retenção/fechado e nó desconectado); ruído de
convergência bloqueava vazamentos válidos em 113/116/215/311 → tolerância
pré-origem separada; “manter estado” da bomba bloqueado mesmo suspendendo
reabertura programada → aceito quando há controle no horizonte; padrão do estado
da bomba perdido ao reabrir a Tela 2; horizonte além de 168 h; captura de avisos
não thread-safe; registro do estado na origem (spec §4.2); cache do traçado
memorizando divergência de hash (Fase 1) e teste de cobertura de
`pressure_stats` (Fase 1). Testes de regressão em
`test_scenario_from_monitoring.py`.

## Limitações

- Somente bomba (ligada/desligada) e vazamento; demanda, válvula, velocidade
  relativa e sensores não implementados. Bomba 335 bloqueada; vazamento recusado
  em trechos com controle automático, retenção ou fechados (ex.: 330).
- Horizonte máximo de 24 h e limitado à duração do modelo (168 h).
- Vazamento é demanda fixa (demand-driven), sem dependência de pressão.
- Resultados ficam só na sessão; não há persistência de `Cenario`/parecer
  (contrato 2.10 não tem `componente_tipo` para bomba — decisão do PO).
- CA-006 parcial: não há “Carregar Resultado Ilustrativo”.
- T05-01–T05-03 (interfaces abstratas/serviço com clonagem de `Cenario`) não
  foram implementadas nessa forma.
