<#
PostgreSQL de desenvolvimento isolado. Sem servico Windows, PATH global ou dados reais.
Binarios, dados e segredos ficam no LOCALAPPDATA, fora do repositorio/OneDrive.
#>
[CmdletBinding()]
param([switch]$ResumeSetup)
$ErrorActionPreference = 'Stop'
$pgRuntimeRoot = Join-Path $env:LOCALAPPDATA 'AquaGraph/PostgreSQL-17.11-5'
$utf8 = New-Object System.Text.UTF8Encoding($false)
$runtimeInfo = Join-Path $pgRuntimeRoot 'runtime.json'
if (Test-Path -LiteralPath $runtimeInfo) { throw 'Ambiente ja preparado. Use tools/postgres_dev.ps1; nao reinicializar dados.' }
if (-not (Test-Path -LiteralPath $pgRuntimeRoot)) { New-Item -ItemType Directory -Path $pgRuntimeRoot | Out-Null }
# Restringir todos os arquivos herdados ao usuario Windows atual e SYSTEM.
$identity = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$directoryAcl = New-Object Security.AccessControl.DirectorySecurity
$directoryAcl.SetAccessRuleProtection($true, $false)
foreach ($principal in @($identity, 'NT AUTHORITY\SYSTEM')) {
    $rule = New-Object Security.AccessControl.FileSystemAccessRule($principal, 'FullControl', 'ContainerInherit,ObjectInherit', 'None', 'Allow')
    $directoryAcl.AddAccessRule($rule)
}
if ($ResumeSetup) {
    if (-not (Get-Acl -LiteralPath $pgRuntimeRoot).AreAccessRulesProtected) {
        throw 'Retomada exige diretorio privado previamente configurado.'
    }
} else {
    Set-Acl -LiteralPath $pgRuntimeRoot -AclObject $directoryAcl
}
$archive = Join-Path $pgRuntimeRoot 'postgresql-17.11-5-windows-x64-binaries.zip'
$archiveUrl = 'https://get.enterprisedb.com/postgresql/postgresql-17.11-5-windows-x64-binaries.zip'
if (-not (Test-Path -LiteralPath $archive)) {
    Write-Output 'Baixando PostgreSQL 17.11-5 x64 da EDB...'
    $ProgressPreference = 'SilentlyContinue'
    Invoke-WebRequest -UseBasicParsing -Uri $archiveUrl -OutFile $archive
}
$archiveHash = (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant()
$binRoot = Join-Path $pgRuntimeRoot 'pgsql'
if (-not (Test-Path -LiteralPath (Join-Path $binRoot 'bin/postgres.exe'))) {
    Write-Output 'Extraindo binarios oficiais...'
    Expand-Archive -LiteralPath $archive -DestinationPath $pgRuntimeRoot
}
$postgres = Join-Path $binRoot 'bin/postgres.exe'
$version = & $postgres --version
if ($LASTEXITCODE -ne 0 -or $version -notmatch '17\.11') { throw 'Binario PostgreSQL nao compativel ou falha de execucao.' }
$data = Join-Path $pgRuntimeRoot 'data'
$resumeExisting = Test-Path -LiteralPath $data
if ($resumeExisting -and -not $ResumeSetup) { throw 'Dados existentes preservados. Revisar e usar -ResumeSetup para completar sem reinicializar.' }
$listener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, 55432)
$alreadyRunning = $false
if ($resumeExisting) {
    & (Join-Path $binRoot 'bin/pg_ctl.exe') status -D $data *> $null
    $alreadyRunning = $LASTEXITCODE -eq 0
}
if (-not $alreadyRunning) { try { $listener.Start() } finally { $listener.Stop() } }
$random = [Security.Cryptography.RandomNumberGenerator]::Create()
function New-LocalPassword {
    $bytes = New-Object byte[] 32
    $random.GetBytes($bytes)
    return [Convert]::ToBase64String($bytes)
}
if ($resumeExisting) {
    $savedCredentials = Get-Content -Raw -LiteralPath (Join-Path $pgRuntimeRoot 'credentials.dpapi.json') | ConvertFrom-Json
    function Read-LocalSecret([string]$encrypted) {
        $secure = ConvertTo-SecureString $encrypted
        $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
        try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer) }
        finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer) }
    }
    $adminPassword = Read-LocalSecret $savedCredentials.admin
    $appPassword = Read-LocalSecret $savedCredentials.development
} else {
    $adminPassword = New-LocalPassword
    $appPassword = New-LocalPassword
}
$passwordFile = Join-Path $pgRuntimeRoot 'init-password.tmp'
[IO.File]::WriteAllText($passwordFile, $adminPassword + [Environment]::NewLine, $utf8)
try {
    if (-not $resumeExisting) {
    & (Join-Path $binRoot 'bin/initdb.exe') -D $data -U aquagraph_admin --encoding=UTF8 --locale=C --auth-local=scram-sha-256 --auth-host=scram-sha-256 --pwfile=$passwordFile
    if ($LASTEXITCODE -ne 0) { throw 'initdb falhou; dados parciais preservados para diagnostico.' }
    }
} finally {
    if (Test-Path -LiteralPath $passwordFile) { Remove-Item -LiteralPath $passwordFile }
}
$config = @"

# AquaGraph development only
listen_addresses = '127.0.0.1'
port = 55432
timezone = 'UTC'
password_encryption = 'scram-sha-256'
max_connections = 20
shared_buffers = '64MB'
"@
if (-not $resumeExisting) { [IO.File]::AppendAllText((Join-Path $data 'postgresql.conf'), $config, $utf8) }
$pgpass = Join-Path $pgRuntimeRoot 'pgpass.conf'
[IO.File]::WriteAllText($pgpass, "127.0.0.1:55432:*:aquagraph_admin:$adminPassword`n127.0.0.1:55432:aquagraph_dev:aquagraph_dev:$appPassword`n", $utf8)
$protectedCredentials = @{
    admin = (ConvertTo-SecureString $adminPassword -AsPlainText -Force | ConvertFrom-SecureString)
    development = (ConvertTo-SecureString $appPassword -AsPlainText -Force | ConvertFrom-SecureString)
}
[IO.File]::WriteAllText((Join-Path $pgRuntimeRoot 'credentials.dpapi.json'), ($protectedCredentials | ConvertTo-Json), $utf8)
$ctlOut = Join-Path $pgRuntimeRoot 'pgctl-start.log'
$ctlError = Join-Path $pgRuntimeRoot 'pgctl-start-error.log'
$startArgs = @('start', '-D', ('"' + $data + '"'), '-l', ('"' + (Join-Path $pgRuntimeRoot 'server.log') + '"'), '-w', '-t', '30')
if (-not $alreadyRunning) {
    $started = Start-Process -FilePath (Join-Path $binRoot 'bin/pg_ctl.exe') -ArgumentList $startArgs -WindowStyle Hidden -PassThru -RedirectStandardOutput $ctlOut -RedirectStandardError $ctlError
    $started.WaitForExit()
}
& (Join-Path $binRoot 'bin/pg_ctl.exe') status -D $data
if ($LASTEXITCODE -ne 0) { throw 'Servidor nao iniciou; consultar logs locais.' }
$previousPassfile = $env:PGPASSFILE
$previousClientEncoding = $env:PGCLIENTENCODING
try {
    $env:PGPASSFILE = $pgpass
    $env:PGCLIENTENCODING = 'UTF8'
    # Senha somente pelo stdin, nunca em argumentos ou saida do processo.
    $roleExists = & (Join-Path $binRoot 'bin/psql.exe') -X -w -h 127.0.0.1 -p 55432 -U aquagraph_admin -d postgres -t -A -v ON_ERROR_STOP=1 -c "SELECT 1 FROM pg_roles WHERE rolname='aquagraph_dev';"
    if ($LASTEXITCODE -ne 0) { throw 'Falha na consulta do usuario local.' }
    if ($roleExists -ne '1') {
      "CREATE ROLE aquagraph_dev LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD '$appPassword';" |
        & (Join-Path $binRoot 'bin/psql.exe') -X -w -h 127.0.0.1 -p 55432 -U aquagraph_admin -d postgres -v ON_ERROR_STOP=1
      if ($LASTEXITCODE -ne 0) { throw 'Falha na criacao do usuario de desenvolvimento.' }
    }
    $databaseExists = & (Join-Path $binRoot 'bin/psql.exe') -X -w -h 127.0.0.1 -p 55432 -U aquagraph_admin -d postgres -t -A -v ON_ERROR_STOP=1 -c "SELECT 1 FROM pg_database WHERE datname='aquagraph_dev';"
    if ($LASTEXITCODE -ne 0) { throw 'Falha na consulta do banco local.' }
    if ($databaseExists -ne '1') {
    & (Join-Path $binRoot 'bin/createdb.exe') -w -h 127.0.0.1 -p 55432 -U aquagraph_admin -O aquagraph_dev -E UTF8 aquagraph_dev
    if ($LASTEXITCODE -ne 0) { throw 'Falha na criacao do banco de desenvolvimento.' }
    }
    $smoke = @'
SELECT current_database(), current_user, inet_server_addr(), inet_server_port();
BEGIN;
CREATE TEMP TABLE aquagraph_environment_smoke (id integer PRIMARY KEY, value text NOT NULL);
INSERT INTO aquagraph_environment_smoke VALUES (1, 'development-only');
SELECT count(*) AS smoke_rows FROM aquagraph_environment_smoke;
ROLLBACK;
'@
    $smoke | & (Join-Path $binRoot 'bin/psql.exe') -X -w -h 127.0.0.1 -p 55432 -U aquagraph_dev -d aquagraph_dev -v ON_ERROR_STOP=1
    if ($LASTEXITCODE -ne 0) { throw 'Smoke test do banco falhou.' }
} finally {
    $env:PGPASSFILE = $previousPassfile
    $env:PGCLIENTENCODING = $previousClientEncoding
    $random.Dispose()
    $adminPassword = $null
    $appPassword = $null
}
$runtime = @{
    product = 'AquaGraph development PostgreSQL'; version = $version; build = '17.11-5'; host = '127.0.0.1'; port = 55432
    database = 'aquagraph_dev'; user = 'aquagraph_dev'; admin_user = 'aquagraph_admin'
    binaries = $binRoot; data = $data; passfile = $pgpass
    source_page = 'https://www.enterprisedb.com/download-postgresql-binaries'; source_file = $archiveUrl
    archive_sha256 = $archiveHash; installed_at_utc = [DateTime]::UtcNow.ToString('o')
    windows_service_created = $false; listen_scope = 'loopback only'; smoke_test = 'passed'
}
[IO.File]::WriteAllText($runtimeInfo, ($runtime | ConvertTo-Json), $utf8)
Write-Output 'PostgreSQL de desenvolvimento pronto em 127.0.0.1:55432, banco aquagraph_dev.'
Write-Output 'Credenciais locais protegidas; nao copiadas para o repositorio.'
