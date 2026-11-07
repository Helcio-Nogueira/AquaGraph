# AquaGraph — Testes executáveis e evidências

Estado atualizado em 2026-11-07. Testes Python usam `unittest`, com código em
`implement/src/` e suítes em `implement/tests/`. PostgreSQL real é opt-in;
AppTest do Streamlit valida a UI de consulta integrada à main. Este guia
descreve testes existentes, não declara nova execução nesta atualização.

## Estado por branch

| Código/evidência | Resultado registrado | Limite |
|---|---|---|
| main, backend PND-017 (schema 2) | 43 testes aprovados, zero falhas/erros/ignorados, com PostgreSQL habilitado | Replay local, não implantação externa nem UI complementar na main |
| PND-019, commit 242c79e | 7 testes direcionados aprovados; naquele estágio, regressão de 50 com 39 aprovados e 11 PostgreSQL ignorados sem opt-in | Dataset sintético, não treinamento/calibração |
| Integração complementar, commit ec52038 | 9 testes novos aprovados; suíte completa com PostgreSQL/AppTest: 59 aprovados, zero ignorados | Código na branch feature/f01-integracao-mocks-postgresql-ui, incorporado à main |

A integração complementar e a Tela 1 foram incorporadas à main. A execução mais
recente da Tela 1 registrou **65 testes aprovados, zero ignorados**, em
`implement/data/environment/tela1-monitoramento-validation.json` e
`implement/reports/tela1-monitoramento-tests.log`. As linhas acima representam
estágios históricos, não contagens da suíte atual. AppTest simula eventos do mapa;
inspeção visual e cliques físicos no navegador continuam sem validação.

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

AppTest é um dos cinco testes da classe PostgreSQL complementar, não uma suíte
adicional a somar aos 59. Os testes do cliente/serviço que controlam subprocess
ou dependências verificam essas fronteiras isoladamente; não substituem os
testes do PostgreSQL real. Net3 é referência sintética EPANET; mocks são
identificados. Nenhum desses dados é apresentado como telemetria de concessionária.

## Execução reproduzível

Pré-requisitos: Python 3.12 no venv e pacotes do [requirements.txt](../requirements.txt).
WNTR é usado para ler a referência e conferir séries; não há nova simulação por
consulta da UI. Execute os comandos abaixo a partir de `implement`.

### Suíte sem integração PostgreSQL

```powershell
..\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

Na main, a revisão registrou 43 descobertos: 32 aprovados e 11 ignorados sem
opt-in. O skip é explícito e significa que a integração real não foi executada.
As classes opt-in da feature incluem também o teste AppTest com banco real.

### PostgreSQL real

Usar somente `127.0.0.1:55432/aquagraph_dev`, conforme
[POSTGRES-DEV.md](../implement/tools/POSTGRES-DEV.md) e
[REPLAY-POSTGRES.md](../implement/src/persistence/REPLAY-POSTGRES.md).
Runtime, credenciais e cluster ficam fora do Git. Não apontar testes para banco
de produção ou de avaliadores. A instância deve estar preparada e com as
migrações do recorte aplicado: 001/002 na main; 003 também na feature.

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
O recorte complementar não conclui F01/F02/F03 multifonte. GIS/SCADA completos,
mapa com CRS comprovado, timeline SCADA, controles visuais do relógio, Tela 2,
calibração F07/F10, implantação externa, backups/restauração e inspeção visual
no navegador permanecem fora do aceite registrado.

Os cenários canônicos de [validacao.md](validacao.md) são a referência de produto;
esta matriz de testes identifica cobertura concreta, não aprovação automática
de todos os critérios. Resultado computacional/sintético não é validação
operacional. Atualização documental não reexecuta nem amplia evidências antigas.
