<# Controle explicito da instancia local AquaGraph; nunca imprime credenciais. #>
[CmdletBinding()]
param(
    [ValidateSet('Status', 'Start', 'Stop', 'Check', 'Sql')]
    [string]$Action = 'Status',
    [string]$SqlFile
)
$ErrorActionPreference = 'Stop'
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
$oldPassfile = $env:PGPASSFILE
$oldEncoding = $env:PGCLIENTENCODING
try {
    $env:PGPASSFILE = $info.passfile
    $env:PGCLIENTENCODING = 'UTF8'
    $psql = Join-Path $info.binaries 'bin/psql.exe'
    $connection = @('-X', '-w', '-h', $info.host, '-p', [string]$info.port, '-U', $info.user, '-d', $info.database, '-v', 'ON_ERROR_STOP=1')
    if ($Action -eq 'Sql') {
        if (-not $SqlFile) { throw 'Sql exige -SqlFile com arquivo SQL revisado.' }
        $sqlPath = (Resolve-Path -LiteralPath $SqlFile).Path
        & $psql @connection -f $sqlPath
    } else {
        $query = @'
SELECT json_build_object(
  'database', current_database(), 'user', current_user,
  'server_version', current_setting('server_version'),
  'listen_addresses', current_setting('listen_addresses'),
  'port', current_setting('port'), 'timezone', current_setting('timezone'),
  'encoding', current_setting('server_encoding'),
  'is_superuser', current_setting('is_superuser'));
BEGIN;
CREATE TEMP TABLE aquagraph_environment_check (id integer PRIMARY KEY);
INSERT INTO aquagraph_environment_check VALUES (1);
SELECT count(*) AS temporary_rows FROM aquagraph_environment_check;
ROLLBACK;
'@
        $query | & $psql @connection
    }
    if ($LASTEXITCODE -ne 0) { throw 'Verificacao/SQL falhou.' }
} finally {
    $env:PGPASSFILE = $oldPassfile
    $env:PGCLIENTENCODING = $oldEncoding
}
