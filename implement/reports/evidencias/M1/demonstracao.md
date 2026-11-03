# Evidência da demonstração — M1

Demonstração do M1 (`docs/plano/05-marcos.md` §5.6, M1, "Demonstração"), executada em 2026-11-03 (UTC)
no passo de fechamento FECHA-M1, na branch `feature/mvp-aquagraph` sobre `d5aab12` (REV-M1). Máquina de
desenvolvimento: Windows 11 (`Windows-11-10.0.26200-SP0`), Python 3.12.0, PostgreSQL 17.11 local
(`127.0.0.1:55432`, instância de desenvolvimento desta máquina, DEC-026). Comandos rodados no Git Bash a
partir de `implement/`; `PY` = `/c/Users/lucas/.venvs/aquagraph/Scripts/python.exe`, com
`PYTHONIOENCODING=utf-8`. Sem `implement/.env`: valem os padrões de `src/config.py` (banco `aquagraph_dev`,
schema `aquagraph`, `pgpass-processos.conf` dos processos).

Os trechos abaixo são cópias literais das saídas. Nenhuma senha foi exibida: as conexões usam o
`pgpass-processos.conf` (fora do repositório, em `%LOCALAPPDATA%\AquaGraph`), e nenhum comando desta
demonstração usou o superusuário. As consultas de estado e de acesso foram feitas por um script auxiliar
fora do repositório (`demo_m1.py`, no scratchpad da sessão), que só usa `src.config` e
`src.persistence.postgres.engine.criar_engine` e imprime nomes, contagens e SQLSTATE.

Rótulo (AGENTS.md §2, regra 10): demonstração local de ambiente e de persistência da base fixa Net3
(dados **simulados**, `source = simulado`), não validação operacional.

## 1. `powershell -File tools\postgres_dev.ps1 -Action Check`

```text
== 2026-11-03T03:25:58Z
$ powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/postgres_dev.ps1 -Action Check
{"database" : "aquagraph_dev", "user" : "aquagraph_dev", "server_version" : "17.11", "listen_addresses" : "127.0.0.1", "port" : "55432", "timezone" : "UTC", "encoding" : "UTF8", "is_superuser" : "off", "createdb" : false, "createrole" : false}
BEGIN
CREATE TABLE
INSERT 0 1
 temporary_rows 
----------------
              1
(1 row)

ROLLBACK
Check aprovado: PostgreSQL 17.11 em 127.0.0.1:55432, usuario aquagraph_dev sem superusuario.
exit=0
```

Escuta conferida também pelo sistema (CA-048 local):

```text
$ netstat -an | grep 55432
  TCP    127.0.0.1:55432        0.0.0.0:0              LISTENING
```

## 2. Estado do `aquagraph_dev` antes da demonstração

Como `aquagraph_dev` (dono, sem `SET ROLE`). O schema `aquagraph` ainda não existia: a importação abaixo
é a primeira deste banco (a TNET3-08 e a REV-M1 só usaram schemas temporários do `aquagraph_test`).

```text
== 2026-11-03T03:26:28Z estado antes
{
 "banco": "aquagraph_dev",
 "usuario": "aquagraph_dev",
 "schema": "aquagraph",
 "schemas": [
  "information_schema",
  "public"
 ],
 "alembic_version": null
}
exit=0
```

## 3. Migrações no `aquagraph_dev` (`alembic upgrade head`)

Pré-requisito da importação (docstring de `tools/importar_preparacao.py`; `tools/POSTGRES-DEV.md`, passo 3).
O DDL foi revisado antes com `upgrade head --sql` (219 linhas, saída 0: `CREATE SCHEMA IF NOT EXISTS
"aquagraph"`, 7 tabelas, 2 índices, `id_canonico`, gatilhos append-only, 5 views `security_barrier`,
grants por papel e a `v_replay_ativo` da 0001a; nenhum `DROP`).

```text
== 2026-11-03T03:26:41Z upgrade head
$ PY -B -m alembic -c alembic.ini upgrade head
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
INFO  [alembic.runtime.migration] Running upgrade  -> 0001, replay_temporal — referência hidráulica, reprodução temporal, views não-futuro e grants (TNET3-07).
INFO  [alembic.runtime.migration] Running upgrade 0001 -> 0001a, replay_ativo_pendente — `v_replay_ativo` devolve a execução ativa, inclusive a `pendente` (REV-M1).
exit=0
$ PY -B -m alembic -c alembic.ini current
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
0001a (head)
exit=0
```

Depois da migração: schemas `aquagraph`, `information_schema` e `public`; `alembic_version` = `0001a`;
as 7 tabelas-base com 0 linhas.

## 4. Importação de `reference-v1` (aceita) e reimportação (recusada)

```text
== 2026-11-03T03:26:50Z importar 1
$ PY -B tools/importar_preparacao.py --preparacao data/prepared/net3/reference-v1
importada: net3-preparation-c27d1b287d984975aaf955f37bf10eed em aquagraph_dev/aquagraph — manifest_sha256 331762ceaf04c7dc16dc19845b0b50bdcbead67f11fb9035e17117d03505c845, network_sha256 ea3e825c4fef0b5cba47fb06301bc85253f18b6364dc96c44d9fb492c40faa52, 169 amostras, 16393 linhas de nó, 20111 de ligação, fonte simulado
{"resultado": "importada", "preparacao": "data\\prepared\\net3\\reference-v1", "banco": "aquagraph_dev", "schema": "aquagraph", "usuario": "aquagraph_dev", "papel": "aquagraph_prep", "id": "net3-preparation-c27d1b287d984975aaf955f37bf10eed", "manifest_sha256": "331762ceaf04c7dc16dc19845b0b50bdcbead67f11fb9035e17117d03505c845", "network_sha256": "ea3e825c4fef0b5cba47fb06301bc85253f18b6364dc96c44d9fb492c40faa52", "contagens": {"samples": 169, "nodes": 97, "links": 119, "node_rows": 16393, "link_rows": 20111}}
exit=0
== 2026-11-03T03:26:52Z importar 2
$ PY -B tools/importar_preparacao.py --preparacao data/prepared/net3/reference-v1
recusada: preparação já registrada (append-only): net3-preparation-c27d1b287d984975aaf955f37bf10eed
{"resultado": "recusada", "preparacao": "data\\prepared\\net3\\reference-v1", "banco": "aquagraph_dev", "schema": "aquagraph", "usuario": "aquagraph_dev", "papel": "aquagraph_prep", "id": "net3-preparation-c27d1b287d984975aaf955f37bf10eed", "manifest_sha256": "331762ceaf04c7dc16dc19845b0b50bdcbead67f11fb9035e17117d03505c845", "network_sha256": "ea3e825c4fef0b5cba47fb06301bc85253f18b6364dc96c44d9fb492c40faa52", "contagens": {"samples": 169, "nodes": 97, "links": 119, "node_rows": 16393, "link_rows": 20111}}
exit=1
```

Estado depois das duas execuções (como `aquagraph_dev`): uma única preparação registrada, com os hashes,
as contagens e a proveniência (CA-021); a segunda execução não gravou nada (CA-040: as contagens são as da
primeira importação, sem duplicação).

```text
 "alembic_version": [
  "0001a"
 ],
 "contagens": {
  "hydraulic_preparations": 1,
  "hydraulic_samples": 169,
  "hydraulic_node_results": 16393,
  "hydraulic_link_results": 20111,
  "replay_runs": 0,
  "replay_releases": 0,
  "replay_transitions": 0
 },
 "preparacoes": [
  {
   "id": "net3-preparation-c27d1b287d984975aaf955f37bf10eed",
   "scenario_id": "net3-reference-v1",
   "network_sha256": "ea3e825c4fef0b5cba47fb06301bc85253f18b6364dc96c44d9fb492c40faa52",
   "manifest_sha256": "331762ceaf04c7dc16dc19845b0b50bdcbead67f11fb9035e17117d03505c845",
   "sample_count": 169,
   "sample_step_s": 3600,
   "source": "simulado",
   "contract_version": 1
  }
 ]
```

O `network_sha256` é o SHA-256 aprovado da Net3 (`docs/auditoria.md` §5 e §6). 16.393 = 169 × 97 nós e
20.111 = 169 × 119 ligações.

Hash do manifesto e CRLF (R08; DEC-041, item 5): a cópia de trabalho do manifesto tem CRLF
(`core.autocrlf=true`) e outro SHA-256; o `manifest_sha256` importado é o dos bytes LF versionados.

```text
$ git cat-file blob HEAD:implement/data/prepared/net3/reference-v1/manifest.json | sha256sum
331762ceaf04c7dc16dc19845b0b50bdcbead67f11fb9035e17117d03505c845 *-
$ sha256sum implement/data/prepared/net3/reference-v1/manifest.json
3e1df4b8358a2da7759522847211cf6b4b7a7d3a800f0617bd81c577c4be77ff *implement/data/prepared/net3/reference-v1/manifest.json
```

## 5. Consulta como papel de aplicação numa tabela-base: `permission denied`

Login do Web App `aquagraph_app_login` (membro só de `aquagraph_app`, sem `SET ROLE`; senha só pelo
`pgpass-processos.conf`), no schema `aquagraph` do `aquagraph_dev`. `SELECT 1 FROM <tabela> LIMIT 1` em
cada tabela-base, cada um num savepoint desfeito; depois, leitura de uma view.

```text
== 2026-11-03T03:26:59Z app
{
 "usuario": "aquagraph_app_login",
 "schema": "aquagraph",
 "tabelas_base": {
  "hydraulic_preparations": "42501: permission denied for table hydraulic_preparations",
  "hydraulic_samples": "42501: permission denied for table hydraulic_samples",
  "hydraulic_node_results": "42501: permission denied for table hydraulic_node_results",
  "hydraulic_link_results": "42501: permission denied for table hydraulic_link_results",
  "replay_runs": "42501: permission denied for table replay_runs",
  "replay_releases": "42501: permission denied for table replay_releases",
  "replay_transitions": "42501: permission denied for table replay_transitions"
 },
 "view": "v_replay_ativo legível: 0 linha(s)",
 "current_user": "aquagraph_app_login"
}
exit=0
```

O papel de aplicação só lê as views (aqui, `v_replay_ativo` sem execução, 0 linhas): a fronteira de
privilégios da TNET3-07 vale no banco de desenvolvimento, não só nos schemas temporários dos testes.

## 6. Evidência do PO intacta e ambiente

```text
$ git diff --quiet HEAD -- implement/data/environment/postgres-dev-validation.json && echo "PO intacto vs HEAD"
PO intacto vs HEAD
$ git log --oneline 7d238b1..HEAD -- implement/data/environment/postgres-dev-validation.json
(vazio: nenhum commit do M1 tocou o arquivo; último commit que o tocou: 0e6d380, 2026-11-01)
$ sha256sum implement/data/environment/postgres-dev-validation.json
376a60875e9b8365f7dd3d87c991bec0f9887ca4b2dd3510ff7253b6c202ee19 *implement/data/environment/postgres-dev-validation.json
$ PY -B tools/verificar_ambiente.py --lock
"ok": true, saída 0 (61 pins conferidos, nenhuma divergência)
```

## 7. Efeito desta demonstração no banco de desenvolvimento

A demonstração deixa, de propósito, o schema `aquagraph` do `aquagraph_dev` migrado até `0001a` e com a
preparação `net3-preparation-c27d1b287d984975aaf955f37bf10eed` registrada (append-only: não se remove).
É a base fixa persistida que o M2 (worker e reprodução) consome. Os testes não usam o `aquagraph_dev`
para escrita (`CasoPostgres` usa o `aquagraph_test`); a suíte completa foi rodada de novo depois da
demonstração (relatório do marco, seção 4).
