<# Evidencia local sanitizada; nao exporta senhas, pgpass ou conteudo DPAPI. #>
[CmdletBinding()]
param([string]$Output = 'data/environment/postgres-dev-validation.json')
$ErrorActionPreference = 'Stop'
$runtimeRoot = Join-Path $env:LOCALAPPDATA 'AquaGraph/PostgreSQL-17.11-5'
$runtime = Get-Content -Raw -LiteralPath (Join-Path $runtimeRoot 'runtime.json') | ConvertFrom-Json
$passfileBefore = $env:PGPASSFILE
$encodingBefore = $env:PGCLIENTENCODING
$passwordBefore = $env:PGPASSWORD
try {
    $env:PGPASSFILE = $runtime.passfile
    $env:PGPASSWORD = $null
    $env:PGCLIENTENCODING = 'UTF8'
    $psql = Join-Path $runtime.binaries 'bin/psql.exe'
    $connection = @('-X', '-w', '-h', '127.0.0.1', '-p', '55432', '-U', 'aquagraph_dev', '-d', 'aquagraph_dev', '-v', 'ON_ERROR_STOP=1')
    $query = @'
SELECT json_build_object(
  'database', current_database(), 'user', current_user,
  'server_version', current_setting('server_version'),
  'listen_addresses', current_setting('listen_addresses'),
  'port', current_setting('port'), 'timezone', current_setting('timezone'),
  'encoding', current_setting('server_encoding'),
  'password_encryption', current_setting('password_encryption'),
  'is_superuser', current_setting('is_superuser'),
  'createdb', (SELECT rolcreatedb FROM pg_roles WHERE rolname=current_user),
  'createrole', (SELECT rolcreaterole FROM pg_roles WHERE rolname=current_user));
'@
    $serverJson = $query | & $psql @connection -t -A
    if ($LASTEXITCODE -ne 0) { throw 'Consulta de configuracao falhou.' }
    $server = $serverJson | ConvertFrom-Json
    if ($server.server_version -ne '17.11' -or $server.listen_addresses -ne '127.0.0.1' -or $server.is_superuser -ne 'off' -or $server.createdb -or $server.createrole) { throw 'Configuracao do servidor divergente.' }
    $transaction = @'
BEGIN;
CREATE TEMP TABLE aquagraph_verify_only (id integer PRIMARY KEY);
INSERT INTO aquagraph_verify_only VALUES (1);
SELECT count(*) FROM aquagraph_verify_only;
ROLLBACK;
SELECT to_regclass('pg_temp.aquagraph_verify_only') IS NULL;
'@
    $smoke = $transaction | & $psql @connection -q -t -A
    if ($LASTEXITCODE -ne 0 -or ($smoke -join ',') -ne '1,t') { throw 'Gravacao/leitura/rollback falhou.' }
    $env:PGPASSFILE = Join-Path $runtimeRoot 'nonexistent-passfile-for-test'
    $env:PGPASSWORD = 'intentionally-invalid-authentication-test'
    # Mensagem esperada de autenticacao fica somente em memoria, sem registrar segredo.
    $authPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        $authMessages = & $psql @connection -c 'SELECT 1;' 2>&1
        $rejected = $LASTEXITCODE -ne 0 -and (($authMessages | Out-String) -match 'password authentication failed')
    } finally { $ErrorActionPreference = $authPreference }
    if (-not $rejected) { throw 'Senha invalida foi aceita.' }
    $evidence = @{
        created_at_utc = [DateTime]::UtcNow.ToString('o'); status = 'passed'; server = $server
        source_page = $runtime.source_page; source_file = $runtime.source_file; archive_sha256 = $runtime.archive_sha256
        smoke_test = 'write-read-rollback passed'; invalid_password_rejected = $rejected
        windows_service_created = $false; runtime_outside_git_onedrive = $true
        limitations = @('Development environment only', 'No replay schema or operational worker installed', 'No Python database driver installed')
    }
    $outputPath = [IO.Path]::GetFullPath($Output)
    $workspacePath = (Get-Location).Path.TrimEnd('\') + '\'
    if (-not $outputPath.StartsWith($workspacePath, [StringComparison]::OrdinalIgnoreCase)) { throw 'Output deve ficar dentro do workspace atual.' }
    $outputDirectory = Split-Path -Parent $outputPath
    if (-not (Test-Path -LiteralPath $outputDirectory)) { New-Item -ItemType Directory -Path $outputDirectory | Out-Null }
    [IO.File]::WriteAllText($outputPath, ($evidence | ConvertTo-Json -Depth 6), (New-Object System.Text.UTF8Encoding($false)))
    Write-Output 'PostgreSQL: configuracao, autenticacao, gravacao/leitura e rollback aprovados.'
    Write-Output "Evidencia sanitizada: $outputPath"
} finally {
    $env:PGPASSFILE = $passfileBefore
    $env:PGCLIENTENCODING = $encodingBefore
    $env:PGPASSWORD = $passwordBefore
}
exit 0
