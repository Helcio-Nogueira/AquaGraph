# AquaGraph — Testes executáveis e evidências

Estado atualizado em 2026-11-10. Testes Python usam `unittest`, com código em
`implement/src/` e suítes em `implement/tests/`. PostgreSQL real é opt-in;
AppTest do Streamlit valida as Telas 1 e 2. Este guia descreve testes existentes e
resultados registrados nos relatórios; não declara nova execução nesta atualização.

## Estado por branch

| Código/evidência | Resultado registrado | Limite |
|---|---|---|
| main, backend PND-017 (schema 2) | 43 testes aprovados, zero falhas/erros/ignorados, com PostgreSQL habilitado | Replay local, não implantação externa nem UI complementar na main |
| PND-019, commit 242c79e | 7 testes direcionados aprovados; naquele estágio, regressão de 50 com 39 aprovados e 11 PostgreSQL ignorados sem opt-in | Dataset sintético, não treinamento/calibração |
| Integração complementar, commit ec52038 | 9 testes novos aprovados; suíte completa com PostgreSQL/AppTest: 59 aprovados, zero ignorados | Código na branch feature/f01-integracao-mocks-postgresql-ui, incorporado à main |
| main atual, `9e54a84` (F05 e F07) | 118 aprovados com PostgreSQL descartável em 10/11/2026 (registro da integração em `docs/pendencias.md`) | Árvore idêntica à de `8c53853`; suíte não repetida na integração |
| `feature/tela1-ao-vivo`, `2da42ed` | Suíte completa: 164 aprovados, zero falhas/erros/ignorados (`implement/reports/tela1-ao-vivo-tests.log`) | Depois das correções da revisão (`c5c25f2`), só testes afetados: 54 aprovados; a suíte completa sobre `d75cd59` foi interrompida por falta de memória após 85 aprovados |
| `feature/f06-sensores-virtuais` | Suíte completa: 135 executados, 132 aprovados, 3 erros de tempo limite do AppTest da Tela 1 (`implement/reports/f06-sensores-virtuais-tests.log`) | Erros atribuídos à concorrência no banco compartilhado (seção "Memória, concorrência e banco de desenvolvimento"); os 17 testes novos da F06 passaram |
| `feature/ui-explicacoes-visual`, `74810ff` (TUI-01) | Suíte completa: 186 aprovados (`implement/reports/ui-explicacoes-visual-tests.log`) | Antes da TUI-02, do merge das correções da F06 (piso do limiar) e do code review |
| `feature/ui-explicacoes-visual`, `73d652d` (TUI-02 parte B) | Testes focados de UI, F06 e mapa: 81 aprovados (`implement/reports/ui-explicacoes-visual-tui02b-tests.log`) | Antes do code review |
| `feature/ui-explicacoes-visual`, `a644030` (árvore final do código) | **Suíte completa: 203 aprovados em 664,365 s, OK**, sem outras suítes concorrentes (log `implement/reports/ui-explicacoes-visual-suite-final.log`; relatório `implement/reports/ui-explicacoes-visual.md`, seção "Suíte final") | São os 118 da `main` mais os testes novos das três frentes. Depois dele, `12542a0` (alinhamento da linha de controles da Tela 1) passou nos 45 testes de interface afetados; os demais commits mudam só documentação |

Cada linha vale só para o código e a data indicados; a contagem atual da branch é a da
última linha. Antes da main atual, a Tela 1 de `6d5f040` registrou 65 testes aprovados,
zero ignorados, em `implement/data/environment/tela1-monitoramento-validation.json` e
`implement/reports/tela1-monitoramento-tests.log`. AppTest simula eventos do mapa; as
verificações em navegador de 10/11 (Chrome headless) estão nos relatórios das entregas e
não substituem a homologação visual pelo PO.

## Suítes e rastreabilidade

| Recorte | Teste existente | Comportamento verificado |
|---|---|---|
| T01-01/09: domínio e armazenamento | test_data_store.py; test_incerteza_cadastral.py | Tipos, cópias/isolamento, IDs duplicados, desconhecidos e enum de incerteza sem redução automática de prioridade |
| Preparação hidráulica Net3 | test_hydraulic_preparation.py | Hashes, unidades SI/canônicas, contagens, pressões negativas e velocidade desconhecida das bombas preservadas |
| Relógio do replay | test_replay_clock.py | Limites 59/60 s, atraso, idempotência, pausa/retomada, conclusão e bloqueio de consulta futura |
| Fronteira de importação/cliente | test_replay_importer.py; test_postgres_client.py | Hash inválido recusado, velocidade obrigatória em Pipe/Valve, timeout e credenciais fora dos argumentos |
| Serviço de replay | test_replay_service.py | Cadência, interrupção e falhas transitórias com dependências controladas em teste |
| PostgreSQL real, PND-017 | test_replay_postgres.py | Importação idempotente, constraint de velocidade, rollback, conexão interrompida, concorrência, fila, papéis e referência imutável |
| PND-019 (242c79e) | test_complementary_mocks.py | 117 IDs Pipe, determinismo byte a byte, faixas/lacunas, cronologia, vínculos, recusa de sobrescrita e INP adulterado |
| Ingestão complementar (ec52038) | test_mock_integration.py: ComplementaryAdapterTests (4 testes) | Payload estável, hashes, UTC, unidades, inválidos retidos, órfãos e conflitos preservados |
| PostgreSQL/UI complementar (ec52038) | test_mock_integration.py: ComplementaryPostgresTests (5 testes) | 168 registros, idempotência, rollback, papéis restritos, fatos futuros ocultos e snapshot sem mutação |
| Apresentação complementar (ec52038) | test_streamlit_real_desconhecidos_historico_e_rerun_sem_avancar | AppTest com PostgreSQL real: seleção, Desconhecido, histórico/origens e atualização sem avanço do cursor |
| Tela 1: mapa e ponto de atenção | test_schematic_map.py; test_attention_service.py | Traçado com vértices, seleção, legenda por modo, halo dos candidatos; queda de pelo menos 1 mca em relação à média, com 2 amostras ou mais (DEC-023) |
| Tela 2: cenários (F05) | test_scenario_from_monitoring.py | Origem imutável, execução pareada, ΔP/ΔQ, pendência antes de executar, isolamento CA-020 (AppTest com PostgreSQL) |
| F07 | test_priority_incomplete.py; test_priority_training.py; test_priority_review.py | CA-009 na heurística v2, experimento RF sintético, validação temporal e fila experimental |
| Velocidade do replay (TAV-01) | test_replay_speed_postgres.py | A 30 s/h, amostra 1 aos 30 s e 2 aos 60 s ativos; 60 s/h inalterado; outros valores recusados pelo banco |
| Avaliação agendada (TAV-02/03) | test_risk_monitor.py (sem banco); test_tela1_ao_vivo_postgres.py | Níveis nos limiares de 10 e 20 mca, payload, falha isolada que não trava a liberação; gravação idempotente, recusa de amostra futura, append-only, views limitadas ao cursor, série Net3 completa |
| Lançador (TAV-04) | test_demo_ao_vivo.py | Argumentos inválidos recusados antes do banco; cria a 30 s/h, avalia e pausa ao sair, também em erro |
| Tela 1 ao vivo (TAV-05) e `run_status` | test_tela1_ao_vivo_ui.py | Amostra nova sem clicar, trecho mantido, chave desligada só com "Atualizar consulta", pausa interrompe o acompanhamento, painel "Situações mais críticas", ida e volta da Tela 2, ordem da primeira dobra; `RunStatusTests` sem banco: estimativa, pausa e ausência da migração 005 |
| Sensores virtuais (F06) | test_sensor_no_gain.py; test_virtual_sensor_invariance.py; test_sensor_planner_app.py | CA-008 (nó 60 sem ganho), piso do limiar, sensores fora da simulação, Tela 2 com a terceira opção (AppTest com PostgreSQL) |
| Explicações (TUI-01) | test_ui_explicacoes.py | "Como ler esta tela", glossário, limiares lidos das constantes dos serviços, percurso Tela 1 → Tela 2 → sensores com `help=` e legendas |

AppTest é um dos cinco testes da classe PostgreSQL complementar, não uma suíte
adicional a somar aos 59. Os testes do cliente/serviço que controlam subprocess
ou dependências verificam essas fronteiras isoladamente; não substituem os
testes do PostgreSQL real. Net3 é referência sintética EPANET; mocks são
identificados. Nenhum desses dados é apresentado como telemetria de concessionária.

## Execução reproduzível

Pré-requisitos: Python 3.12 no venv e pacotes do [requirements.txt](../requirements.txt).
WNTR é usado para ler a referência e conferir séries; a UI da Tela 1 não simula por
consulta. A Tela 2 e os testes F05/F06 rodam simulações WNTR sob solicitação. Os
comandos desta seção partem de `implement`, exceto o primeiro bloco, que parte da raiz.

### Comando usado nas entregas de 10/11/2026

Na raiz do repositório (PowerShell), com PostgreSQL iniciado e migrações aplicadas:

```powershell
$env:PYTHONPATH = "implement"
$env:AQUAGRAPH_POSTGRES_TESTS = "1"   # sem esta variável, os testes com banco são ignorados (skip explícito)
.\.venv\Scripts\python.exe -B -m unittest discover -s implement/tests -p "test_*.py" -v
```

Para um módulo só: `$env:PYTHONPATH = "implement;implement/tests"` e
`.\.venv\Scripts\python.exe -B -m unittest -v test_tela1_ao_vivo_ui`.

### Suíte sem integração PostgreSQL

```powershell
..\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

Registro histórico da main de 07/11: 43 descobertos, 32 aprovados e 11 ignorados sem
opt-in. O skip é explícito e significa que a integração real não foi executada.
As classes opt-in da feature incluem também o teste AppTest com banco real.

### PostgreSQL real

Usar somente `127.0.0.1:55432/aquagraph_dev`, conforme
[POSTGRES-DEV.md](../implement/tools/POSTGRES-DEV.md) e
[REPLAY-POSTGRES.md](../implement/src/persistence/REPLAY-POSTGRES.md).
Runtime, credenciais e cluster ficam fora do Git. Não apontar testes para banco
de produção ou de avaliadores. A instância deve estar preparada e com as
migrações do recorte aplicado: 001 a 003 na main; 001 a 005 em
`feature/ui-explicacoes-visual` (004 velocidade, 005 avaliações agendadas; schema 5).

```powershell
.\tools\postgres_dev.ps1 -Action Start
..\.venv\Scripts\python.exe -B tools/replay_db.py apply
$previousOptIn = $env:AQUAGRAPH_POSTGRES_TESTS
try {
    $env:AQUAGRAPH_POSTGRES_TESTS = '1'
    ..\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) { throw 'Suíte falhou; consultar saída.' }
} finally {
    $env:AQUAGRAPH_POSTGRES_TESTS = $previousOptIn
}
```

IDs exclusivos isolam reproduções de teste. O tearDown encerra replays de teste;
registros ficam preservados para auditoria. Objetos auxiliares de falha são
removidos pelo teste correspondente. Não recriar/apagar cluster para limpar
resultados. Ao encerrar uma sessão dedicada, parar a instância conforme o guia
de operação, respeitando outras reproduções locais em uso.

### Testes direcionados da feature aprovada

Os arquivos abaixo exigem o checkout ec52038 (ou incorporação posterior à main).

```powershell
..\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_complementary_mocks.py -v
# Com PostgreSQL iniciado, schema 3 e opt-in habilitado conforme o bloco acima:
..\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_mock_integration.py -v
```

Streamlit 1.67.0 fornece `streamlit.testing.v1.AppTest`; o teste carrega
`src/ui/app.py` diretamente, sem precisar iniciar servidor HTTP ou abrir navegador.
O banco continua real. AppTest aprovado não comprova inspeção visual no navegador.

## Memória, concorrência e banco de desenvolvimento

Observado nas entregas de 10/11/2026, na mesma máquina e no mesmo PostgreSQL de
desenvolvimento:

- **Uma suíte completa por vez.** Duas execuções completas foram encerradas por falta de
  memória na máquina (Tela 1 ao vivo, após 85 aprovados; TUI-02 parte A, logo no início).
  Com outras suítes rodando no mesmo banco, três AppTest da Tela 1 passaram do tempo limite
  (20 e 30 s) na suíte da F06; a primeira renderização da Tela 1 chegou a 26–32 s tanto na
  base quanto na branch. Não rodar Streamlit, lançador ou outra suíte em paralelo com a
  suíte completa.
- **O banco acumula reproduções de teste.** Cada teste com banco usa IDs únicos; o
  tearDown encerra a reprodução, mas os registros ficam para auditoria. Foram contadas 264
  reproduções numa medida, 488 (com 563.667 linhas em `aq_operational.nodes`) em outra e 941
  na última. Com 488 reproduções e outras suítes em paralelo, `snapshot` levou 17,9 s. A
  otimização da Tela 1 ao vivo (predicados por reprodução e índice) levou a mesma consulta
  de 6,6–7,1 s para cerca de 0,16 s com 264 reproduções. `replays()` levou cerca de 0,14 s
  com 941 reproduções (324 KiB). Não há limpeza automática; limpar exige decisão
  explícita. Não recriar nem apagar o cluster para isso.
- **Tempo da suíte não é comparável entre execuções.** Depende da carga no banco: 466,7 s
  (164 testes), 553,8 s (186 testes) e 664,4 s (203 testes, sem outras suítes
  concorrentes); 970,2 s (135 testes) com outras suítes em paralelo.
- **Reproduções de verificação.** Lançador e testes deixam as reproduções pausadas ou
  encerradas; conferir que nenhuma ficou em `executando` antes de medir tempos.

## Manifestos, logs e prova de relógio real

Na main, evidência de 43 testes/schema 2:

- [Resumo da suíte](../implement/data/environment/replay-postgres-final-tests.json).
- [Manifesto schema 2](../implement/data/environment/replay-postgres-validation-schema-v2.json).
- [Log correspondente](../implement/reports/replay-postgres-schema-v2-tests.log).

Na feature ec52038: `implement/data/environment/integration-mocks-postgres-validation.json`
e `implement/reports/integration-mocks-postgres-tests.log`, com relatório formal
`implement/reports/integration-mocks-postgresql.md`. Registram 59 aprovados,
schema 3, hashes das migrações e do log, 168 registros/117 tubulações, prova de
3600 s simulados em 61,443276 s reais e amostra futura oculta.

O verificador executa a suíte com opt-in, prova o relógio real, encerra seu
worker/agendador e pausa a reprodução de prova. Exige caminhos de saída novos
para preservar evidências anteriores. Exemplo para nova execução da feature,
com banco preparado e schema compatível:

```powershell
..\.venv\Scripts\python.exe -B tools/verify_replay_postgres.py --output data/environment/integration-mocks-validation-nova.json --test-log reports/integration-mocks-tests-novos.log
```

Não usar o verificador antigo da main para declarar validação do schema 3:
seu registro de migrações/evidências pertence ao backend anterior. A regeneração
deve usar o código correspondente ao schema do banco, sem downgrade silencioso.
Cada entrega confere `git diff --check`, hashes, versões, resultados e skips;
um log só comprova a execução e a versão às quais está associado.

## Limites do aceite

Há testes locais, PostgreSQL real e AppTest executados; não há evidência do ciclo
operacional completo Detecta → Localiza → Investiga → Prioriza → Aprende.
O recorte complementar não conclui F01/F02/F03 multifonte. A Tela 2 existe no recorte
bomba 10, vazamento e sensores virtuais. Em 10/11/2026 os agentes conferiram as telas em
Chrome headless (Playwright), com capturas fora do repositório; isso não é homologação
visual pelo PO. GIS/SCADA completos, mapa com CRS comprovado, timeline SCADA, controles
visuais do relógio, detector F10, calibração do F07 e dos limiares de risco, implantação
externa e backups/restauração permanecem fora do aceite registrado.

Os cenários canônicos de [validacao.md](validacao.md) são a referência de produto;
esta matriz de testes identifica cobertura concreta, não aprovação automática
de todos os critérios. Resultado computacional/sintético não é validação
operacional. Atualização documental não reexecuta nem amplia evidências antigas.
