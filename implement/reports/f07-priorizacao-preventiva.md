# Entrega — Priorização preventiva com incerteza cadastral (Fase 3, F07)

Data: 2026-11-08. Branch `feature/f07-priorizacao-preventiva` (worktree própria),
empilhada sobre `feature/f05-tela2-simulacao`. Decisão: DEC-025 (provisória).

## Tarefas

- **T07-02/T07-03** — `implement/src/services/priority_service.py`: índice
  relativo em [0, 1] por **heurística transparente** (pesos declarados para
  Material, Ano de Instalação, Histórico de Falhas e Pressão média das amostras
  liberadas), imputação conservadora P75 do setor para fatores ausentes, termo
  aditivo `ajuste_incerteza` e piso “media” para incerteza alta/indeterminada.
  Saída no contrato `AvaliacaoPrioridade`/`FatorPrioridade` (DEC-014).
- **T07-04** — `implement/src/ui/maintenance_prioritizer.py`: painel na Tela 1
  com métricas, tabela ordenável (índice, categoria, selo “Incerteza Elevada —
  Cadastro Incompleto”, fatores ausentes, recomendação), filtro, detalhamento
  por fator e “Ver trecho no mapa”.
- **T07-05** — camada no mapa (toggle): cores por categoria e tracejado para
  incerteza elevada; seleção dourada preservada.
- **T07-07 / CA-009** — `implement/tests/test_priority_incomplete.py` e AppTest
  `test_ranking_preventivo_f07_na_tela1_sem_rebaixar_incompletos`.

## Evidências

Comando (raiz da worktree, PowerShell, PostgreSQL ativo):

```text
$env:PYTHONPATH = "implement"; $env:AQUAGRAPH_POSTGRES_TESTS = "1"
.\.venv\Scripts\python.exe -B -m unittest discover -s implement/tests -p "test_*.py" -v
```

Resultado e log: ver `implement/reports/f07-priorizacao-preventiva-tests.log`
(resumo no fim deste arquivo).

Dataset mock na amostra 25: 10 crítica, 50 alta, 54 média, 3 baixa; os 19
trechos com incerteza alta ficam entre as posições 1 e 55 de 117. Navegador:
camada F07 ligada no mapa, tabela ordenada e detalhamento do trecho 325
(“Incerteza Alta — Dados Insuficientes”, fatores ausentes Material e Histórico).

## Limitações

- Não é o modelo preditivo treinado da DEC-008 (T07-01/T07-08 pendentes,
  PND-011); `propensao_falha_12m` carrega o índice heurístico por exigência do
  contrato e não é probabilidade calibrada.
- Pesos, fragilidades e limiares são declarados, não calibrados; todo o cadastro
  é mock (nenhum trecho recebe incerteza “baixa”).
- Sensibilidade interativa de pesos (T07-06) não implementada.
- Seletor “Dataset complementar”: resolvido na Fase 1 (o dataset versionado
  `mocks/net3-complementar/v1` passou a ser o padrão; ver
  `tela1-refinamento-visual.md`).

## Resultado da suíte

```text
Ran 90 tests in 182.385s
OK
```

Zero falhas, erros ou testes ignorados (90 = 85 da Fase 2 + 5 novos), após o
merge do ajuste do seletor de dataset; a execução anterior registrou 89 OK.
Execução anterior, antes do merge das correções da revisão: 85 testes OK.

Roteiro de homologação no navegador (Chrome, código final desta branch):
reprodução `net3-integracao-mocks-v1` + dataset `mock-e6404068…`; clique no
trecho 131 (dourado, ficha com vazão/velocidade/pressões); “Ver mais opções” →
“Voltar ao mapa” mantendo 131; “Simular intervenção” na amostra 49 → bomba 10
desligada: ΔQ −94,11 L/s no trecho 131, maior queda −29,50 mca no nó 10,
reprodução e pré-origem verificadas; retorno à Tela 1 com amostra 49 e trecho
131 preservados enquanto a reprodução avançava. Reprodução deixada pausada na
amostra 53.
