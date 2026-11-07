# PostgreSQL local de desenvolvimento

Pré-requisito do replay operacional, separado da preparação de resultados.
Usa os binários PostgreSQL 17.11-5 x64 da EDB, fonte indicada na página oficial
do PostgreSQL para Windows. Não adiciona pacote Python ou driver nesta etapa.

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
.\tools\verify_postgres_dev.ps1
.\tools\postgres_dev.ps1 -Action Stop
.\tools\postgres_dev.ps1 -Action Start
# Executar somente SQL revisado para este banco de desenvolvimento:
.\tools\postgres_dev.ps1 -Action Sql -SqlFile caminho\arquivo.sql
```

Check verifica conexão, versão, restrição de escuta, UTF-8, UTC e privilégios.
Cria uma tabela temporária, grava, lê e faz rollback; não modifica tabelas de produto.
Nenhum driver Python foi adicionado. A entrega PND-017 usa o psql instalado,
tabelas/funções transacionais e papéis separados para preparação, worker,
agendamento e leitura. Procedimento: src/persistence/REPLAY-POSTGRES.md.
As novas credenciais também ficam somente no pgpass privado; não são versionadas.
O servidor local não equivale a implantação externa ou integração das telas.

## Resultado observado em 2026-11-01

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
