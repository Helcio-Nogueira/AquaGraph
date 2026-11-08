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
  navegador e ≤ 1,5e-5 L/s nos testes).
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
Ran 80 tests in 151.263s
OK
```

Log: `implement/reports/f05-tela2-simulacao-tests.log` (71 da Fase 1 + 9 novos).

Navegador (Chrome, reprodução `net3-integracao-mocks-v1` em execução):
amostra 20 → bomba 10 ligada: ΔQ no trecho 101 = +208,94 L/s, verificação
de reprodução e pré-origem “Verificada”; amostra 25 → vazamento de 10 L/s no
trecho 101: ΔQ montante +4,78 L/s, maior queda −0,37 mca no nó 10. “Voltar ao
monitoramento” manteve o trecho 101 e os valores do snapshot da amostra 25.

## Limitações

- Somente bomba (ligada/desligada) e vazamento; demanda, válvula, velocidade
  relativa e sensores não implementados. Bomba 335 bloqueada.
- Vazamento é demanda fixa (demand-driven), sem dependência de pressão.
- Resultados ficam só na sessão; não há persistência de `Cenario`/parecer
  (contrato 2.10 não tem `componente_tipo` para bomba — decisão do PO).
- CA-006 parcial: não há “Carregar Resultado Ilustrativo”.
- T05-01–T05-03 (interfaces abstratas/serviço com clonagem de `Cenario`) não
  foram implementadas nessa forma.
