<# Controle explicito da instancia local AquaGraph; nunca imprime credenciais.
   Check e Sql conectam como o usuario de desenvolvimento (runtime.json: user), sem superusuario.
   O superusuario local (runtime.json: admin_user) so e usado em Sql com o interruptor explicito -AsAdmin (DEC-026).
   Check falha se a versao, a escuta, a porta ou os privilegios divergirem do esperado (CA-048 local).
   PrepararAcessos (TOP-05; DEC-026, item 4) e ferramenta de administracao: depois de tools/db_bootstrap.py, cria
   (como admin_user) o login aquagraph_app_login, membro de aquagraph_app, com senha aleatoria guardada por DPAPI em
   credentials.dpapi.json, e REGRAVA por inteiro o pgpass-processos.conf (aquagraph_dev e aquagraph_app_login para
   aquagraph_dev, aquagraph_test e os bancos de -Banco), sem nenhuma linha do superusuario. Idempotente.
   Senha do login (REV-M1): o servidor recebe so o verificador SCRAM-SHA-256 calculado aqui
   (ConvertTo-VerificadorScram), nunca a senha em claro; e a sessao do comando desliga o registro de
   comandos (log_min_error_statement = panic, log_statement = none), para que nem o verificador va ao
   server.log se o CREATE/ALTER falhar. #>
[CmdletBinding()]
param(
    [ValidateSet('Status', 'Start', 'Stop', 'Check', 'Sql', 'PrepararAcessos')]
    [string]$Action = 'Status',
    [string]$SqlFile,
    [switch]$AsAdmin,
    [string[]]$Banco
)
$ErrorActionPreference = 'Stop'
# Verificador SCRAM-SHA-256 no formato do PostgreSQL (RFC 5802 e 7677): PBKDF2-HMAC-SHA256 com salt aleatorio
# de 16 bytes e 4096 iteracoes; StoredKey = SHA256(HMAC(salted, 'Client Key')); ServerKey = HMAC(salted,
# 'Server Key'). A senha gerada por PrepararAcessos e Base64 (ASCII), em que o SASLprep e a identidade.
# Testado em tests/test_pg_conexao.py contra o hashlib do Python (REV-M1).
function ConvertTo-VerificadorScram([string]$Senha, [byte[]]$Sal = $null, [int]$Iteracoes = 4096) {
    if (-not $Sal) {
        $Sal = New-Object byte[] 16
        $aleatorio = [Security.Cryptography.RandomNumberGenerator]::Create()
        try { $aleatorio.GetBytes($Sal) } finally { $aleatorio.Dispose() }
    }
    $pbkdf2 = [Security.Cryptography.Rfc2898DeriveBytes]::new([Text.Encoding]::UTF8.GetBytes($Senha), $Sal, $Iteracoes, [Security.Cryptography.HashAlgorithmName]::SHA256)
    try { $salgada = $pbkdf2.GetBytes(32) } finally { $pbkdf2.Dispose() }
    $hmac = [Security.Cryptography.HMACSHA256]::new($salgada)
    try {
        $chaveCliente = $hmac.ComputeHash([Text.Encoding]::ASCII.GetBytes('Client Key'))
        $chaveServidor = $hmac.ComputeHash([Text.Encoding]::ASCII.GetBytes('Server Key'))
    } finally { $hmac.Dispose() }
    $sha = [Security.Cryptography.SHA256]::Create()
    try { $guardada = $sha.ComputeHash($chaveCliente) } finally { $sha.Dispose() }
    return ('SCRAM-SHA-256$' + $Iteracoes + ':' + [Convert]::ToBase64String($Sal) + '$' + [Convert]::ToBase64String($guardada) + ':' + [Convert]::ToBase64String($chaveServidor))
}
if ($AsAdmin -and $Action -ne 'Sql') { throw '-AsAdmin so vale com -Action Sql; Check e as demais acoes nunca usam o superusuario.' }
if ($Banco -and $Action -ne 'PrepararAcessos') { throw '-Banco so vale com -Action PrepararAcessos.' }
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
if ($Action -eq 'PrepararAcessos') {
    # Senhas so por DPAPI (leitura) e pelo stdin do psql (nunca em argumentos, saida ou repositorio).
    $appLogin = 'aquagraph_app_login'
    $nomeValido = '^[a-z_][a-z0-9_]{0,62}$'
    $bancos = @($info.database, 'aquagraph_test')
    foreach ($nome in @($Banco)) {
        if (-not $nome) { continue }
        if ($nome -cnotmatch $nomeValido) { throw "Nome de banco invalido em -Banco: $nome" }
        if ($bancos -notcontains $nome) { $bancos += $nome }
    }
    $usuarios = @($info.user, $appLogin)
    $utf8 = New-Object System.Text.UTF8Encoding($false)
    $credFile = Join-Path $runtimeRoot 'credentials.dpapi.json'
    $procPass = Join-Path $runtimeRoot 'pgpass-processos.conf'
    if (-not (Test-Path -LiteralPath $credFile)) { throw 'credentials.dpapi.json ausente; executar setup_postgres_dev.ps1 primeiro.' }
    if (-not $info.admin_user) { throw 'runtime.json sem admin_user; PrepararAcessos indisponivel.' }
    $cred = Get-Content -Raw -LiteralPath $credFile | ConvertFrom-Json
    function Read-LocalSecret([string]$encrypted) {
        $secure = ConvertTo-SecureString $encrypted
        $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
        try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer) }
        finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer) }
    }
    $psql = Join-Path $info.binaries 'bin/psql.exe'
    $admin = @('-X', '-w', '-q', '-h', $info.host, '-p', [string]$info.port, '-U', $info.admin_user, '-d', 'postgres', '-v', 'ON_ERROR_STOP=1', '-v', 'VERBOSITY=terse', '-t', '-A')
    # Comando com segredo: SQL so pelo stdin; stdout e stderr descartados (ErrorActionPreference local
    # 'Continue' para o PowerShell 5.1 nao converter o stderr num erro que repetiria a mensagem). A sessao
    # (superusuario) desliga antes o registro de comandos: com o padrao log_min_error_statement = error, um
    # CREATE/ALTER que falhasse iria inteiro para o server.log (REV-M1).
    $semRegistro = 'SET log_min_error_statement = panic; SET log_statement = none; '
    function Invoke-PsqlSigiloso([string]$comando) {
        $anterior = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        try { $null = ($semRegistro + $comando) | & $psql @admin 2>&1; return $LASTEXITCODE }
        finally { $ErrorActionPreference = $anterior }
    }
    $oldPassfile = $env:PGPASSFILE
    $oldEncoding = $env:PGCLIENTENCODING
    $devPassword = $null
    $appPassword = $null
    try {
        $env:PGCLIENTENCODING = 'UTF8'
        $env:PGPASSFILE = $info.passfile
        $papelApp = & $psql @admin -c "SELECT 1 FROM pg_roles WHERE rolname = 'aquagraph_app' AND NOT rolcanlogin;"
        if ($LASTEXITCODE -ne 0) { throw 'Consulta do papel aquagraph_app falhou.' }
        if ($papelApp -ne '1') { throw 'Papel NOLOGIN aquagraph_app ausente: executar tools/db_bootstrap.py antes de PrepararAcessos.' }
        $devPassword = Read-LocalSecret $cred.development
        $temSegredo = @($cred.PSObject.Properties.Name) -contains 'app_login'
        if ($temSegredo) {
            $appPassword = Read-LocalSecret $cred.app_login
        } else {
            # Segredo novo gravado ANTES de criar o login: uma falha depois nao perde a senha.
            $bytes = New-Object byte[] 32
            $random = [Security.Cryptography.RandomNumberGenerator]::Create()
            try { $random.GetBytes($bytes) } finally { $random.Dispose() }
            $appPassword = [Convert]::ToBase64String($bytes)
            $cifrada = ConvertTo-SecureString $appPassword -AsPlainText -Force | ConvertFrom-SecureString
            $cred | Add-Member -NotePropertyName 'app_login' -NotePropertyValue $cifrada -Force
            [IO.File]::WriteAllText($credFile, ($cred | ConvertTo-Json), $utf8)
        }
        $loginExiste = & $psql @admin -c "SELECT 1 FROM pg_roles WHERE rolname = '$appLogin';"
        if ($LASTEXITCODE -ne 0) { throw 'Consulta do login falhou.' }
        if ($loginExiste -ne '1' -or -not $temSegredo) {
            # So o verificador SCRAM vai ao servidor; a senha em claro fica no DPAPI e no pgpass dos processos.
            $verificador = ConvertTo-VerificadorScram $appPassword
        }
        if ($loginExiste -ne '1') {
            $codigo = Invoke-PsqlSigiloso "CREATE ROLE $appLogin LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS IN ROLE aquagraph_app PASSWORD '$verificador';"
            if ($codigo -ne 0) { throw "Falha na criacao do login $appLogin (mensagem omitida para nao expor segredo)." }
            Write-Output "Login $appLogin criado (membro de aquagraph_app; senha aleatoria guardada por DPAPI)."
        } elseif (-not $temSegredo) {
            $codigo = Invoke-PsqlSigiloso "ALTER ROLE $appLogin PASSWORD '$verificador';"
            if ($codigo -ne 0) { throw "Falha ao redefinir a senha de $appLogin (mensagem omitida)." }
            Write-Output "Login $appLogin ja existia sem segredo DPAPI: senha redefinida e guardada por DPAPI."
        } else {
            Write-Output "Login $appLogin ja existe; nada criado."
        }
        $membro = @'
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_auth_members m JOIN pg_roles r ON r.oid = m.roleid JOIN pg_roles u ON u.oid = m.member
                  WHERE r.rolname = 'aquagraph_app' AND u.rolname = 'aquagraph_app_login') THEN
    GRANT aquagraph_app TO aquagraph_app_login;
    RAISE NOTICE 'membership aquagraph_app -> aquagraph_app_login concedida';
  END IF;
END
$$;
'@
        $membro | & $psql @admin
        if ($LASTEXITCODE -ne 0) { throw 'Falha ao conferir a membership do login.' }
        # Regrava o arquivo dos processos por inteiro (a ACL privada vem da pasta; nenhuma linha do superusuario).
        $linhas = foreach ($nome in $bancos) {
            "$($info.host):$($info.port):${nome}:$($info.user):$devPassword"
            "$($info.host):$($info.port):${nome}:${appLogin}:$appPassword"
        }
        [IO.File]::WriteAllText($procPass, (($linhas -join "`n") + "`n"), $utf8)
        $linhas = $null
        # Conferido por SID (o nome do SYSTEM muda com o idioma do Windows).
        $regras = (Get-Acl -LiteralPath $procPass).GetAccessRules($true, $true, [Security.Principal.SecurityIdentifier])
        $sids = @($regras | ForEach-Object { $_.IdentityReference.Value } | Sort-Object -Unique)
        $permitidas = @([Security.Principal.WindowsIdentity]::GetCurrent().User.Value, 'S-1-5-18')
        $estranhas = @($sids | Where-Object { $permitidas -notcontains $_ })
        $identidades = @($regras | ForEach-Object { $_.IdentityReference.Translate([Security.Principal.NTAccount]).Value } | Sort-Object -Unique)
        if ($estranhas.Count -gt 0) { throw ('ACL de pgpass-processos.conf com acessos alem do usuario e SYSTEM: ' + ($estranhas -join ', ')) }
        Write-Output ("pgpass-processos.conf regravado: usuarios " + ($usuarios -join ', ') + "; bancos " + ($bancos -join ', ') + "; sem " + $info.admin_user + "; ACL: " + ($identidades -join ', ') + '.')
        # Conferencia: cada usuario conecta em cada banco so pelo arquivo dos processos.
        $env:PGPASSFILE = $procPass
        foreach ($nome in $bancos) {
            foreach ($usuario in $usuarios) {
                $anterior = $ErrorActionPreference
                $ErrorActionPreference = 'Continue'
                try {
                    $resultado = & $psql -X -w -q -h $info.host -p ([string]$info.port) -U $usuario -d $nome -t -A -v ON_ERROR_STOP=1 -c "SELECT current_user || ' em ' || current_database() || ', superusuario ' || current_setting('is_superuser');" 2>&1
                    $codigo = $LASTEXITCODE
                } finally { $ErrorActionPreference = $anterior }
                if ($codigo -ne 0) { throw "Conexao de $usuario em $nome pelo pgpass-processos.conf falhou: $resultado" }
                Write-Output "  ok: $resultado"
            }
        }
        Write-Output 'PrepararAcessos concluido. Nenhuma senha foi exibida.'
    } finally {
        $env:PGPASSFILE = $oldPassfile
        $env:PGCLIENTENCODING = $oldEncoding
        $devPassword = $null
        $appPassword = $null
        $verificador = $null
    }
    exit 0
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
