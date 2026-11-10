# Entrega — Tela 1: Centro Operacional (Fase 1)

Data: 2026-11-08. Branch `feature/tela1-refinamento-visual` (worktree própria),
base `main` @ `6dcba1f`. Decisão registrada: DEC-023 (provisória).

## Tarefas

- **TELA1-01** — cabeçalho “AquaGraph · Centro Operacional”, estado da reprodução
  (“Monitoramento Operacional ao Vivo” só com estado `executando`), badge do
  snapshot exibido, selo de dados sintéticos e KPIs: 117 tubulações, 65,7 km
  (soma das extensões do modelo Net3 — o “136 km” do vídeo de referência é da
  cidade fictícia), instante simulado e amostra liberada.
- **TELA1-02** — mapa esquemático em `#071b2c`, traçado `#27c7e8`, seleção
  `#f5b83d`; nós por tipo (junções, tanques, reservatórios) sem capturar o
  clique; ficha rápida em cartões (vazão, velocidade, pressões nas extremidades),
  “Ver mais opções” e “Voltar ao mapa” preservando seleção e instante.
- **TELA1-03 / T04-03 (parcial, descritivo)** — ponto de atenção investigativo:
  maior queda de pressão de junção vs. média das amostras já liberadas, Nível A
  (setor Net3), Nível B (trechos adjacentes, área de busca em km) e Nível C fora
  do escopo; botões “Inspecionar trecho”. Não é detecção F10 nem vazamento.

## Evidências

```text
# Raiz da worktree, PowerShell
$env:PYTHONPATH = "implement"; $env:AQUAGRAPH_POSTGRES_TESTS = "1"
.\.venv\Scripts\python.exe -B -m unittest discover -s implement/tests -p "test_*.py" -v
Ran 71 tests in 180.232s
OK
```

Log: `implement/reports/tela1-refinamento-visual-tests.log` (65 testes da base
+ 6 novos: `test_attention_service.py` e
`test_cabecalho_kpis_e_ponto_de_atencao_nivel_b_sem_avancar`).

Inspeção no navegador (Chrome, `http://127.0.0.1:8501`, reprodução
`net3-integracao-mocks-v1` em execução): cabeçalho/KPIs/banner exibidos; clique
físico na linha do trecho 147 o realçou em dourado e atualizou a ficha;
“Ver mais opções” → “Voltar ao mapa” manteve 147 e os mesmos valores. A primeira
versão deixava o marcador de nó capturar o clique; corrigido com `hoverinfo=skip`.

## Revisão independente (2026-11-08)

Correções após revisão: o cache do traçado passou a ser indexado pelo hash real
do INP (divergência não fica memorizada) e o AppTest do banner confere que
`pressure_stats` cobre exatamente as amostras 0..5 liberadas, com médias iguais
às lidas pelo leitor restrito. Suíte reexecutada: `Ran 71 tests in 142.350s — OK`; após o ajuste do seletor de dataset: `Ran 72 tests in 182.186s — OK`
(log atualizado).

## Seletor de dataset (2026-11-08, após homologação)

No banco compartilhado com a suíte, datasets importados pelos testes (p.ex.
`mock-91c7…`, referência +1 h) apareciam antes do versionado e o seletor abria
neles. `NetworkQueryService.datasets` agora coloca primeiro o ID determinístico
do dataset `mocks/net3-complementar/v1` para a preparação da reprodução
(`versioned_dataset_id`, mesma regra de `integration_service.dataset_identifier`);
os demais continuam selecionáveis. Teste:
`test_dataset_versionado_e_o_padrao_do_seletor`.

## Limitações

- Limiar heurístico de 1,0 mca, não calibrado; as quedas da série Net3 decorrem
  de demanda/bombas (não há vazamento injetado). Com < 2 amostras, o banner
  informa indisponibilidade.
- T04-01/T04-02 (ocorrência, evidências, hipóteses) e F10 continuam pendentes.
- Mapa continua esquemático, sem CRS (DEC-022).
