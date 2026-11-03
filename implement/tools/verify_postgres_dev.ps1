<# Evidencia local sanitizada; nao exporta senhas, pgpass ou conteudo DPAPI.
   -Output e obrigatorio e nao tem padrao (DEC-026, item 2). Antes de qualquer conexao, recusa:
   - a evidencia do PO (data/environment/postgres-dev-validation.json), sempre, mesmo com -Force;
   - um destino que ja existe, salvo com -Force (para regenerar a evidencia desta maquina);
   - um destino fora do diretorio atual.
   Nesta maquina, a partir de implement/:
   .\tools\verify_postgres_dev.ps1 -Output data/environment/postgres-dev-validation-lucas.json #>
[CmdletBinding()]
param([string]$Output, [switch]$Force)
$ErrorActionPreference = 'Stop'
$protectedName = 'postgres-dev-validation.json'
if (-not $Output) { throw "Informe -Output (sem padrao; DEC-026). Ex.: -Output data/environment/postgres-dev-validation-<maquina>.json. Nunca $protectedName (evidencia do PO)." }
$outputPath = [IO.Path]::GetFullPath($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Output))
$protectedPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot "../data/environment/$protectedName"))
if ([string]::Equals($outputPath, $protectedPath, [StringComparison]::OrdinalIgnoreCase) -or [string]::Equals((Split-Path -Leaf $outputPath), $protectedName, [StringComparison]::OrdinalIgnoreCase)) {
    throw "Recusado: $protectedName e a evidencia do PO e nunca e sobrescrito; use outro -Output."
}
$workspacePath = (Get-Location).ProviderPath.TrimEnd('\') + '\'
if (-not $outputPath.StartsWith($workspacePath, [StringComparison]::OrdinalIgnoreCase)) { throw 'Output deve ficar dentro do workspace atual.' }
if (Test-Path -LiteralPath $outputPath -PathType Container) { throw "Recusado: -Output e um diretorio: $outputPath" }
if ((Test-Path -LiteralPath $outputPath) -and -not $Force) { throw "Recusado: -Output ja existe: $outputPath. Use -Force somente para regenerar a evidencia desta maquina." }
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
    # CA-048 local: todos os sockets em escuta na porta ficam no loopback.
    $listenSockets = @(Get-NetTCPConnection -LocalPort 55432 -State Listen -ErrorAction Stop | ForEach-Object { "$($_.LocalAddress):$($_.LocalPort)" } | Sort-Object -Unique)
    if ($listenSockets.Count -eq 0 -or @($listenSockets | Where-Object { $_ -ne '127.0.0.1:55432' }).Count -gt 0) { throw 'Escuta fora do loopback ou ausente na porta 55432.' }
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
    $evidence = [ordered]@{
        created_at_utc = [DateTime]::UtcNow.ToString('o'); status = 'passed'; server = $server
        listen_sockets = $listenSockets
        source_page = $runtime.source_page; source_file = $runtime.source_file; archive_sha256 = $runtime.archive_sha256
        runtime_installed_at_utc = $runtime.installed_at_utc
        smoke_test = 'write-read-rollback passed'; invalid_password_rejected = $rejected
        windows_service_created = $false; runtime_outside_git_onedrive = $true
        generated_by = 'implement/tools/verify_postgres_dev.ps1'
        limitations = @('Development environment only', 'No replay schema or operational worker installed', 'No Python database driver installed', 'Evidence of this development machine only; the PO evidence is postgres-dev-validation.json')
    }
    $outputDirectory = Split-Path -Parent $outputPath
    if (-not (Test-Path -LiteralPath $outputDirectory)) { New-Item -ItemType Directory -Path $outputDirectory | Out-Null }
    $bytes = (New-Object System.Text.UTF8Encoding($false)).GetBytes(($evidence | ConvertTo-Json -Depth 6))
    # Sem -Force, CreateNew garante que nenhum arquivo existente seja sobrescrito, mesmo se surgir depois da checagem.
    $mode = if ($Force) { [IO.FileMode]::Create } else { [IO.FileMode]::CreateNew }
    $stream = [IO.File]::Open($outputPath, $mode, [IO.FileAccess]::Write)
    try { $stream.Write($bytes, 0, $bytes.Length) } finally { $stream.Dispose() }
    Write-Output 'PostgreSQL: configuracao, escuta em loopback, autenticacao, gravacao/leitura e rollback aprovados.'
    Write-Output "Evidencia sanitizada: $outputPath"
} finally {
    $env:PGPASSFILE = $passfileBefore
    $env:PGCLIENTENCODING = $encodingBefore
    $env:PGPASSWORD = $passwordBefore
}
exit 0
