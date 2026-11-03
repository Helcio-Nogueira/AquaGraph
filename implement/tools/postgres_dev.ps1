<# Controle explicito da instancia local AquaGraph; nunca imprime credenciais.
   Check e Sql conectam como o usuario de desenvolvimento (runtime.json: user), sem superusuario.
   O superusuario local (runtime.json: admin_user) so e usado em Sql com o interruptor explicito -AsAdmin (DEC-026).
   Check falha se a versao, a escuta, a porta ou os privilegios divergirem do esperado (CA-048 local). #>
[CmdletBinding()]
param(
    [ValidateSet('Status', 'Start', 'Stop', 'Check', 'Sql')]
    [string]$Action = 'Status',
    [string]$SqlFile,
    [switch]$AsAdmin
)
$ErrorActionPreference = 'Stop'
if ($AsAdmin -and $Action -ne 'Sql') { throw '-AsAdmin so vale com -Action Sql; Check e as demais acoes nunca usam o superusuario.' }
$runtimeRoot = Join-Path $env:LOCALAPPDATA 'AquaGraph/PostgreSQL-17.11-5'
$infoFile = Join-Path $runtimeRoot 'runtime.json'
if (-not (Test-Path -LiteralPath $infoFile)) { throw 'Instancia nao preparada; executar setup_postgres_dev.ps1 primeiro.' }
$info = Get-Content -Raw -LiteralPath $infoFile | ConvertFrom-Json
$pgCtl = Join-Path $info.binaries 'bin/pg_ctl.exe'
if ($Action -eq 'Start') {
    & $pgCtl status -D $info.data *> $null
    if ($LASTEXITCODE -eq 0) { Write-Output 'PostgreSQL ja esta iniciado.'; exit 0 }
    $startArgs = @('start', '-D', ('"' + $info.data + '"'), '-l', ('"' + (Join-Path $runtimeRoot 'server.log') + '"'), '-w', '-t', '30')
    $process = Start-Process -FilePath $pgCtl -ArgumentList $startArgs -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $runtimeRoot 'pgctl-start.log') -RedirectStandardError (Join-Path $runtimeRoot 'pgctl-start-error.log')
    $process.WaitForExit()
    & $pgCtl status -D $info.data
    if ($LASTEXITCODE -ne 0) { throw 'Nao foi possivel iniciar; consultar logs locais.' }
    Write-Output 'PostgreSQL iniciado.'
    exit 0
}
if ($Action -eq 'Stop') {
    & $pgCtl stop -D $info.data -m fast -w -t 30
    exit $LASTEXITCODE
}
if ($Action -eq 'Status') {
    & $pgCtl status -D $info.data
    exit $LASTEXITCODE
}
$user = $info.user
if ($AsAdmin) {
    if (-not $info.admin_user) { throw 'runtime.json sem admin_user; -AsAdmin indisponivel.' }
    $user = $info.admin_user
    Write-Warning "Sql -AsAdmin: conectando como o superusuario local ($user). Executar somente SQL administrativo revisado."
}
$oldPassfile = $env:PGPASSFILE
$oldEncoding = $env:PGCLIENTENCODING
try {
    $env:PGPASSFILE = $info.passfile
    $env:PGCLIENTENCODING = 'UTF8'
    $psql = Join-Path $info.binaries 'bin/psql.exe'
    $connection = @('-X', '-w', '-h', $info.host, '-p', [string]$info.port, '-U', $user, '-d', $info.database, '-v', 'ON_ERROR_STOP=1')
    if ($Action -eq 'Sql') {
        if (-not $SqlFile) { throw 'Sql exige -SqlFile com arquivo SQL revisado.' }
        $sqlPath = (Resolve-Path -LiteralPath $SqlFile).Path
        & $psql @connection -f $sqlPath
        if ($LASTEXITCODE -ne 0) { throw 'Execucao do SQL falhou.' }
    } else {
        $query = @'
SELECT json_build_object(
  'database', current_database(), 'user', current_user,
  'server_version', current_setting('server_version'),
  'listen_addresses', current_setting('listen_addresses'),
  'port', current_setting('port'), 'timezone', current_setting('timezone'),
  'encoding', current_setting('server_encoding'),
  'is_superuser', current_setting('is_superuser'),
  'createdb', (SELECT rolcreatedb FROM pg_roles WHERE rolname=current_user),
  'createrole', (SELECT rolcreaterole FROM pg_roles WHERE rolname=current_user));
'@
        $serverJson = $query | & $psql @connection -t -A
        if ($LASTEXITCODE -ne 0) { throw 'Consulta de configuracao falhou.' }
        Write-Output $serverJson
        $server = $serverJson | ConvertFrom-Json
        $divergences = @()
        if ($server.server_version -ne '17.11') { $divergences += 'versao' }
        if ($server.listen_addresses -ne '127.0.0.1') { $divergences += 'listen_addresses' }
        if ($server.port -ne [string]$info.port) { $divergences += 'porta' }
        if ($server.user -ne $info.user) { $divergences += 'usuario' }
        if ($server.is_superuser -ne 'off' -or $server.createdb -or $server.createrole) { $divergences += 'privilegios' }
        if ($server.timezone -ne 'UTC' -or $server.encoding -ne 'UTF8') { $divergences += 'timezone/encoding' }
        if ($divergences.Count -gt 0) { throw ('Configuracao divergente: ' + ($divergences -join ', ') + '.') }
        $transaction = @'
BEGIN;
CREATE TEMP TABLE aquagraph_environment_check (id integer PRIMARY KEY);
INSERT INTO aquagraph_environment_check VALUES (1);
SELECT count(*) AS temporary_rows FROM aquagraph_environment_check;
ROLLBACK;
'@
        $transaction | & $psql @connection
        if ($LASTEXITCODE -ne 0) { throw 'Gravacao/leitura/rollback falhou.' }
        Write-Output "Check aprovado: PostgreSQL $($server.server_version) em $($server.listen_addresses):$($server.port), usuario $($server.user) sem superusuario."
    }
} finally {
    $env:PGPASSFILE = $oldPassfile
    $env:PGCLIENTENCODING = $oldEncoding
}
