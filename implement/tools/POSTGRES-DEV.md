# PostgreSQL local de desenvolvimento

Pré-requisito do replay operacional, separado da preparação de resultados.
Usa os binários PostgreSQL 17.11-5 x64 da EDB, fonte indicada na página oficial
do PostgreSQL para Windows. O driver Python (`psycopg[binary]` 3.3.6) e o
SQLAlchemy 2.1.6 (só Core) entraram na TOP-04 (DEC-027); veja "Conexão da
aplicação e orçamento de conexões". O Alembic 1.20.1, o bootstrap em fases e a
ação `PrepararAcessos`, na TOP-05; veja "Bootstrap, acessos dos processos e migrações".

## Instalação e limites

```powershell
# Em implement, somente se a instância ainda não foi preparada:
.\tools\setup_postgres_dev.ps1
```

O download ZIP tem aproximadamente 382 MB. Dados e binários ficam em
`$env:LOCALAPPDATA\AquaGraph\PostgreSQL-17.11-5`, fora do Git e do OneDrive.
O diretório é restrito ao usuário Windows e SYSTEM. Senhas são aleatórias,
mantidas localmente em arquivo pgpass protegido por ACL e cópia cifrada DPAPI.
Os scripts não exibem senhas e restauram as variáveis de ambiente do processo.
Não copiar esses arquivos para o repositório.

- Conexão: `127.0.0.1:55432`, banco `aquagraph_dev`, usuário `aquagraph_dev`.
- Autenticação: SCRAM-SHA-256; usuário de desenvolvimento sem superuser,
  createdb ou createrole. Administração separada em `aquagraph_admin`.
- UTF-8, timezone UTC; nenhum serviço Windows ou PATH global é criado.
- O servidor é iniciado explicitamente e não é configurado para iniciar com o Windows.
- Sem dados reais, migração de produção, acesso externo ou implantação pública.
- `runtime.json` local registra fonte, versão, SHA-256 observado e smoke test.
  Hash observado não é apresentado como checksum publicado/assinatura da EDB.
- O instalador recusa reinicializar um ambiente existente e preserva dados
  parciais em caso de falha. Não executar novamente para apagar/recriar dados.

## Controle e verificação

Se o setup foi interrompido e ainda não existe runtime.json,
`setup_postgres_dev.ps1 -ResumeSetup` completa a configuração preservando
cluster e credenciais existentes. Não executa initdb nem troca senhas.

```powershell
.\tools\postgres_dev.ps1 -Action Status
.\tools\postgres_dev.ps1 -Action Check
# -Output é obrigatório e não tem padrão (DEC-026); ver "Segunda máquina":
.\tools\verify_postgres_dev.ps1 -Output data\environment\postgres-dev-validation-<maquina>.json
.\tools\postgres_dev.ps1 -Action Stop
.\tools\postgres_dev.ps1 -Action Start
# Executar somente SQL revisado para este banco de desenvolvimento (como aquagraph_dev):
.\tools\postgres_dev.ps1 -Action Sql -SqlFile caminho\arquivo.sql
# SQL administrativo revisado como superusuário local (aquagraph_admin), só com o interruptor:
.\tools\postgres_dev.ps1 -Action Sql -SqlFile caminho\arquivo.sql -AsAdmin
# Login do Web App e arquivo de senhas dos processos (TOP-05; depois de tools\db_bootstrap.py):
.\tools\postgres_dev.ps1 -Action PrepararAcessos
```

Check e Sql conectam como `aquagraph_dev`, sem superusuário. O superusuário
`aquagraph_admin` só é usado com `-Action Sql -AsAdmin`, que emite um aviso, e
internamente pelas ferramentas de administração `PrepararAcessos` e `tools/db_bootstrap.py`;
`-AsAdmin` com qualquer outra ação é recusado (DEC-026, item 4).

Check verifica conexão, versão, restrição de escuta, UTF-8, UTC e privilégios.
Falha (saída 1) se a versão não for 17.11, a escuta não for `127.0.0.1`, a porta
não for a do `runtime.json` ou o usuário tiver superuser, createdb ou createrole.
Cria uma tabela temporária, grava, lê e faz rollback; não modifica tabelas de produto.
O driver Python e o engine existem desde a TOP-04 (`src/persistence/postgres/engine.py`);
os papéis NOLOGIN, o banco `aquagraph_test`, o login `aquagraph_app_login` e o Alembic, desde a
TOP-05 (veja "Bootstrap, acessos dos processos e migrações"). Ainda não há tabelas de replay,
worker ou agendador.
O contrato de preparo/relógio registrado em `contracts/replay-temporal.md` continua
distinto da comprovação da persistência e das consultas operacionais restritas.

## Conexão da aplicação e orçamento de conexões

Desde a TOP-04 (DEC-026, itens 4 e 6; cap. 2 §2.5.8), os processos Python conectam por
`src/persistence/postgres/engine.py` (`criar_engine`, `pg_disponivel`):

- URL `postgresql+psycopg://<usuario>@<host>:<porta>/<banco>`, **sem senha**. A libpq
  lê a senha do arquivo de senhas dos processos (`ConfiguracaoBanco.pgpassfile`, de
  `PGPASSFILE`; no perfil `dev`, `pgpass-processos.conf` ao lado do `runtime.json`).
  O `pgpass.conf` do setup, que tem a senha do superusuário, é recusado pelo engine.
- Sessão com `search_path` = `AQUAGRAPH_DB_SCHEMA` (padrão `aquagraph`), `TimeZone=UTC`,
  `connect_timeout` e `application_name`; com `AQUAGRAPH_DB_PAPEL`, `SET ROLE` no
  evento `connect`, confirmado com COMMIT.
- Com pool: `pool_size`/`max_overflow` de `AQUAGRAPH_DB_POOL_TAMANHO`/`AQUAGRAPH_DB_POOL_EXTRA`,
  `pool_pre_ping=True` e `pool_recycle=1800`, para o engine sobreviver a um `Stop`/`Start`.
  Sem pool (perfil `teste` e ferramentas): `NullPool` e `engine.dispose()` ao terminar.
- Os testes (`tests/test_pg_conexao.py`) nunca ligam o servidor: pulam com motivo quando ele
  está parado e falham com `AQUAGRAPH_EXIGIR_PG=1`.

O arquivo dos processos é gravado por `postgres_dev.ps1 -Action PrepararAcessos` (TOP-05;
veja "Bootstrap, acessos dos processos e migrações"). O arquivo provisório que a TOP-04
criou na máquina `lucas` (só `aquagraph_dev` para o banco `aquagraph_dev`) foi regravado
por inteiro pela `PrepararAcessos` na TOP-05.

## Bootstrap, acessos dos processos e migrações

Desde a TOP-05 (DEC-026, itens 4 e 5; DEC-027, item 1; cap. 2 §2.6.4 e §2.6.6). Uma vez por
cluster, a partir de `implement/`, com o servidor ligado:

```powershell
# 1. Papéis NOLOGIN e banco de teste (como aquagraph_admin; idempotente)
C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe -B tools\db_bootstrap.py
# 2. Login do Web App e arquivo de senhas dos processos (idempotente)
.\tools\postgres_dev.ps1 -Action PrepararAcessos
# 3. Migrações (como aquagraph_dev, pelo pgpass-processos.conf); revisão do DDL antes, com --sql
C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe -B -m alembic -c alembic.ini upgrade head --sql
C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe -B -m alembic -c alembic.ini upgrade head
```

**1. `tools/db_bootstrap.py`** — ferramenta de administração: conecta como `aquagraph_admin`
pelo `pgpass.conf` do setup (o único processo Python que o recebe), em autocommit, e roda em fases:

- (a) no banco `postgres`, `migrations/bootstrap/00_papeis.sql`: papéis **NOLOGIN**
  `aquagraph_app` (Web App), `aquagraph_worker` (worker, agendador, `replay_ctl`) e
  `aquagraph_prep` (importações), sem nenhum privilégio de sistema, e
  `GRANT … TO aquagraph_dev WITH SET TRUE`, em blocos `DO … IF NOT EXISTS`;
- (b) consulta `pg_database` e, só se faltar, `CREATE DATABASE aquagraph_test OWNER aquagraph_dev`
  (UTF8), fora de transação (`CREATE DATABASE` não roda em bloco `DO`);
- (c) o schema `aquagraph` não é criado aqui: fica com o `migrations/env.py`.

O estado é lido do catálogo antes e depois. A saída relata os objetos criados (7 na primeira
execução: 3 papéis, 3 memberships e o banco; **0** na segunda) e termina com uma linha JSON;
saída 1 se algo divergir (ex.: papel com LOGIN), 2 se a instância faltar.
`migrations/bootstrap/vps_01_banco.sql` é o equivalente da fase (b) para a VPS (`psql`, `\gexec`,
variáveis `banco`/`dono`): **preparado, não executado** (DEC-053).

**2. `postgres_dev.ps1 -Action PrepararAcessos [-Banco <nome>[,<nome>]]`** — também ferramenta de
administração (DEC-026, item 4). Exige o bootstrap feito (papel `aquagraph_app`). Lê as senhas de
`credentials.dpapi.json` por DPAPI, sem imprimi-las; cria, como `aquagraph_admin`, o login
`aquagraph_app_login` (LOGIN, membro **só** de `aquagraph_app`, sem outro privilégio) com senha
aleatória guardada no mesmo arquivo DPAPI (chave `app_login`, gravada antes de criar o login; a
senha vai ao `psql` só pelo stdin); e **regrava por inteiro** o `pgpass-processos.conf` com
`aquagraph_dev` e `aquagraph_app_login` para `aquagraph_dev`, `aquagraph_test` e os bancos de
`-Banco` (a TOP-12 acrescenta `aquagraph_restore_test`), **sem nenhuma linha de `aquagraph_admin`**.
O arquivo herda a ACL privada da pasta; a ação confere, por SID, que só o usuário Windows e
SYSTEM têm acesso, e depois conecta cada usuário em cada banco pelo arquivo novo. Idempotente:
uma nova execução não cria nada e regrava o mesmo conteúdo.

**3. Migrações (Alembic 1.20.1, DEC-027).** `implement/alembic.ini` + `implement/migrations/`
(`env.py`, `script.py.mako`, `versions/`), escritos à mão; revisões `versions/NNNN_<nome>.py` com
SQL explícito (`op.execute`), sem `autogenerate`. O `env.py` monta a conexão pelo `src.config`
(`AQUAGRAPH_DB_*`, `PGPASSFILE`), como o dono `aquagraph_dev` (padrão de `AQUAGRAPH_DB_USUARIO`
nas migrações), sem `SET ROLE` e com `NullPool`; executa `CREATE SCHEMA IF NOT EXISTS` antes da
tabela de versão, que fica no próprio schema; aceita `-x schema=<nome>`; e usa
`transaction_per_migration=True`. `src/persistence/postgres/tabelas.py` espelha as revisões, e o
`test_pg_migracoes` compara os dois. Na TOP-05 ainda não há revisão (a `0001_replay_temporal`
vem na TNET3-07): `upgrade head` só cria o schema e a tabela de versão.

**Testes.** `CasoPostgres` (`tests/apoio.py`) usa o banco `aquagraph_test` (nunca o
`aquagraph_dev`) como `aquagraph_dev`, pelo `pgpass-processos.conf`, com `NullPool`; cria um schema
`t_<classe>_<uuid8>` por `alembic upgrade head` no `setUpClass` e o remove com
`DROP SCHEMA … CASCADE` no `tearDownClass`. Sem servidor, sem `aquagraph_test` ou sem o arquivo
dos processos, pula com o motivo (e a dica de rodar o bootstrap e a `PrepararAcessos`); com
`AQUAGRAPH_EXIGIR_PG=1`, falha.

Orçamento (DEC-026, item 6). A instância aceita `max_connections = 20`, com
`superuser_reserved_connections = 3` e `reserved_connections = 0`: sobram **17** conexões para
os processos (conferido pelo `test_pg_conexao`, que também confere a soma abaixo; constante
`ORCAMENTO_CONEXOES` do `engine.py`).

| Processo | Pool (`pool_size`/`max_overflow`) | Conexões máximas |
|---|---|---|
| Web App | 2/2 | 4 |
| Worker | 2/2 | 4 |
| Filho do executor | 1/1 | 2 |
| Agendador | 1/1 | 2 |
| Ferramentas e testes | `NullPool`, `dispose()` ao fim de cada classe de teste | até 5 |
| **Total** | | **17** |

O agendador mantém ainda uma conexão dedicada ao lock consultivo (DEC-026, item 6). Com ela
fora do pool 1/1, o agendador usaria 3 e o total chegaria a 18 (> 17): a TOP-06 deve contá-la
dentro das 2 (por exemplo, pool 1/0 mais a conexão do lock) ou reduzir ferramentas e testes a 4.
Sessões manuais de `psql` entram na cota de ferramentas e testes.

## Resultado observado em 2026-11-01 (máquina do PO)

PostgreSQL 17.11 em 127.0.0.1:55432, UTF8, UTC e SCRAM-SHA-256 confirmados.
Usuário sem superuser/createdb/createrole. Conexão, gravação/leitura, rollback,
rejeição de senha inválida e parada/reinício foram verificados. Evidência
sanitizada: data/environment/postgres-dev-validation.json.

SHA-256 observado do ZIP oficial 17.11-5:
`80379b2c04d51c30225532e0ae04509899141e9957ed096fe749d7fd9df8f82f`.
Não foi comparado com checksum publicado independentemente pela EDB.
Nenhuma credencial foi copiada para o projeto.

Durante o setup foi corrigida a espera do lançador PowerShell: agora aguarda
somente pg_ctl e confirma o status do servidor. A retomada preservou o cluster.
O teste de senha inválida trata a falha esperada e retorna sucesso ao verificá-la.

## Segunda máquina

Cada máquina de desenvolvimento tem a própria instância e a própria evidência
(DEC-026). `data/environment/postgres-dev-validation.json` é a evidência da
máquina do PO e **nunca** é sobrescrito: `verify_postgres_dev.ps1` recusa esse
nome sempre, mesmo com `-Force`, antes de qualquer conexão.

1. Instalar com `.\tools\setup_postgres_dev.ps1` (mesmos parâmetros da DEC-018;
   recusa reinicializar uma instância existente).
2. Ligar com `.\tools\postgres_dev.ps1 -Action Start` (não inicia com o Windows)
   e conferir com `-Action Check`.
3. Gerar a evidência da máquina num arquivo próprio, a partir de `implement/`:

   ```powershell
   .\tools\verify_postgres_dev.ps1 -Output data\environment\postgres-dev-validation-<maquina>.json
   ```

   `-Output` não tem padrão e precisa ficar dentro do diretório atual. Um destino
   que já existe é recusado (saída 1, nada escrito); `-Force` só serve para
   regenerar a evidência da própria máquina. A gravação sem `-Force` usa
   criação exclusiva, de modo que nenhum arquivo existente é sobrescrito.
4. A evidência registra a configuração do servidor, os sockets em escuta na
   porta 55432 (todos em `127.0.0.1`; CA-048 local), o smoke test com rollback e
   a rejeição de senha inválida. Não contém senhas, pgpass, DPAPI nem caminhos
   locais das credenciais.

### Máquina `lucas` (2026-11-02)

Instância 17.11 instalada em 2026-11-02 por `setup_postgres_dev.ps1`
(`runtime.json`: `installed_at_utc` 2026-11-02T16:04:16Z, loopback, sem serviço
Windows, smoke test aprovado; SHA-256 do ZIP igual ao acima). Verificada na
TOP-03: `postgres_dev.ps1 -Action Check` aprovado (17.11 em 127.0.0.1:55432,
`aquagraph_dev` sem superuser, createdb ou createrole) e evidência sanitizada
em `data/environment/postgres-dev-validation-lucas.json`.
