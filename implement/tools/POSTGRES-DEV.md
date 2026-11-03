# PostgreSQL local de desenvolvimento

Pré-requisito do replay operacional, separado da preparação de resultados.
Usa os binários PostgreSQL 17.11-5 x64 da EDB, fonte indicada na página oficial
do PostgreSQL para Windows. O driver Python (`psycopg[binary]` 3.3.6) e o
SQLAlchemy 2.1.6 (só Core) entraram na TOP-04 (DEC-027); veja "Conexão da
aplicação e orçamento de conexões".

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
```

Check e Sql conectam como `aquagraph_dev`, sem superusuário. O superusuário
`aquagraph_admin` só é usado com `-Action Sql -AsAdmin`, que emite um aviso;
`-AsAdmin` com qualquer outra ação é recusado (DEC-026, item 4).

Check verifica conexão, versão, restrição de escuta, UTF-8, UTC e privilégios.
Falha (saída 1) se a versão não for 17.11, a escuta não for `127.0.0.1`, a porta
não for a do `runtime.json` ou o usuário tiver superuser, createdb ou createrole.
Cria uma tabela temporária, grava, lê e faz rollback; não modifica tabelas de produto.
O driver Python e o engine existem desde a TOP-04 (`src/persistence/postgres/engine.py`);
ainda não há papéis NOLOGIN, `aquagraph_test`, tabelas de replay, worker ou agendador.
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

**Acessos dos processos — provisório até a TOP-05.** O `pgpass-processos.conf` definitivo é
gravado por `postgres_dev.ps1 -Action PrepararAcessos` (TOP-05: `aquagraph_dev` e
`aquagraph_app_login` para `aquagraph_dev` e `aquagraph_test`, sem `aquagraph_admin`).
Na máquina `lucas`, a TOP-04 criou uma versão provisória na mesma pasta (ACL herdada:
só o usuário Windows e SYSTEM), com **apenas** a linha de `aquagraph_dev` para o banco
`aquagraph_dev`, copiada do `pgpass.conf` do setup sem exibição; sem linha de
`aquagraph_admin`. Numa segunda máquina, antes da TOP-05, o `test_pg_conexao` pula (ou
falha com `AQUAGRAPH_EXIGIR_PG=1`) com o motivo "`pgpass-processos.conf` ausente". A
`PrepararAcessos` deve regravar o arquivo por inteiro.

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
