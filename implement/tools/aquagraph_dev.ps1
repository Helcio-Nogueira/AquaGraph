<# Lancador local dos processos do AquaGraph (TOP-06.d; cap. 2 Sec. 2.7.1 e 2.7.2; DEC-026, itens 4 e 6).
   Nunca imprime credenciais e nunca le o conteudo do arquivo de senhas.

   Sobe, para e lista os processos da aplicacao, sempre a partir de implement\ e com o Python do venv (3.12),
   cada um com o usuario e o papel PostgreSQL do seu processo:
     worker     python -B -m src.tasks.worker      usuario aquagraph_dev + AQUAGRAPH_DB_PAPEL=aquagraph_worker
     agendador  python -B -m src.tasks.scheduler   usuario aquagraph_dev + AQUAGRAPH_DB_PAPEL=aquagraph_worker
     app        python -B -m streamlit run src\ui\app.py --server.address 127.0.0.1 --server.port <Porta>
                --server.headless true             usuario aquagraph_app_login, sem papel (sem SET ROLE)
   Ambiente de cada processo: o deste terminal + implement\.env (o ambiente tem precedencia, como em src/config.py),
   mais PYTHONUTF8=1, PGPASSFILE e o usuario/papel acima, que sobrepoem os do terminal e os do .env. PGPASSFILE e o
   pgpass-processos.conf (o do ambiente, o do .env ou, sem nenhum, o de %LOCALAPPDATA%\AquaGraph\PostgreSQL-17.11-5);
   o pgpass.conf do setup, que tem a senha do superusuario, e recusado. AQUAGRAPH_DB_PAPEL no .env e recusado: o
   papel e definido aqui, por processo.

   Acoes:
     Iniciar (padrao)        sobe em segundo plano, sem janela, desligado deste terminal; a saida do processo vai para
                             <AQUAGRAPH_DIR_DADOS>\logs\lancador-<componente>.log e o PID para
                             <AQUAGRAPH_DIR_DADOS>\run\<componente>.json. Componente ja ativo nao sobe de novo. Um
                             processo que sai antes de -EsperaS segundos e falha (o fim do log e mostrado).
     Iniciar -PrimeiroPlano  um componente so, neste terminal; Ctrl+C para (parada limpa do worker e do agendador).
     Parar                   encerra a arvore do processo (taskkill /T /F; o filho do executor do worker vai junto).
                             O servidor solta o lock consultivo do agendador quando a conexao cai; uma tarefa
                             interrompida volta a fila pela reconciliacao do agendador (CA-041).
     Status                  estado de cada componente (ativo/parado, PID, inicio e log).

   Exemplos (a partir de implement\; o PostgreSQL ja iniciado e o schema em head, cap. 2 Sec. 2.7.1):
     .\tools\aquagraph_dev.ps1 -Componente todos
     .\tools\aquagraph_dev.ps1 -Componente todos -Acao Status
     .\tools\aquagraph_dev.ps1 -Componente todos -Acao Parar
     .\tools\aquagraph_dev.ps1 -Componente worker -PrimeiroPlano
   Com -Componente todos, o app so sobe se src\ui\app.py existir (nasce na TUI-02); sem ele, e pulado com aviso.
   Saida: 0 = ok; 1 = erro (configuracao recusada, processo que nao subiu ou nao parou). #>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('app', 'worker', 'agendador', 'todos')]
    [string]$Componente,
    [ValidateSet('Iniciar', 'Parar', 'Status')]
    [string]$Acao = 'Iniciar',
    [switch]$PrimeiroPlano,
    [ValidateRange(1024, 65535)]
    [int]$Porta = 8501,
    [string]$Python = (Join-Path $env:USERPROFILE '.venvs\aquagraph\Scripts\python.exe'),
    [ValidateRange(1, 120)]
    [int]$EsperaS = 5
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2

$implement = Split-Path -Parent $PSScriptRoot
$arquivoEnv = Join-Path $implement '.env'
$scriptApp = 'src\ui\app.py'
$pgpassProcessos = 'pgpass-processos.conf'
$pgpassDoSetup = 'pgpass.conf'

# Processos da aplicacao: argumentos, usuario e papel (cap. 2 Sec. 2.7.2; DEC-026, item 4).
$definicoes = [ordered]@{
    worker    = @{ Argumentos = @('-B', '-m', 'src.tasks.worker'); Usuario = 'aquagraph_dev'; Papel = 'aquagraph_worker' }
    agendador = @{ Argumentos = @('-B', '-m', 'src.tasks.scheduler'); Usuario = 'aquagraph_dev'; Papel = 'aquagraph_worker' }
    app       = @{ Argumentos = @('-B', '-m', 'streamlit', 'run', $scriptApp, '--server.address', '127.0.0.1',
                                  '--server.port', "$Porta", '--server.headless', 'true')
                   Usuario = 'aquagraph_app_login'; Papel = $null }
}

# Mesmo formato do src/config.py (ler_arquivo_env): CHAVE=valor, '#' comenta, aspas e comentario apos espaco.
function Read-ArquivoEnv([string]$Caminho) {
    $valores = @{}
    if (-not (Test-Path -LiteralPath $Caminho -PathType Leaf)) { return $valores }
    $numero = 0
    foreach ($bruta in [IO.File]::ReadAllLines($Caminho, [Text.Encoding]::UTF8)) {
        $numero += 1
        $linha = $bruta.Trim()
        if (-not $linha -or $linha.StartsWith('#')) { continue }
        $posicao = $linha.IndexOf('=')
        if ($posicao -lt 1) { throw "${Caminho}:${numero}: linha invalida (esperado CHAVE=valor)" }
        $chave = $linha.Substring(0, $posicao).Trim()
        if ($chave -cnotmatch '^[A-Za-z_][A-Za-z0-9_]*$') { throw "${Caminho}:${numero}: linha invalida (esperado CHAVE=valor)" }
        $valor = $linha.Substring($posicao + 1).Trim()
        if ($valor.Length -gt 0 -and ($valor[0] -eq '"' -or $valor[0] -eq "'")) {
            $fim = $valor.IndexOf($valor[0], 1)
            if ($fim -lt 0) { throw "${Caminho}:${numero}: aspas sem fechamento" }
            $valor = $valor.Substring(1, $fim - 1)
        } else {
            $valor = ($valor -split '\s+#', 2)[0].Trim()
        }
        $valores[$chave] = $valor
    }
    return $valores
}

$doArquivo = Read-ArquivoEnv $arquivoEnv

# Ambiente do terminal > .env > padrao (vazio conta como nao definido).
function Get-Valor([string]$Nome, [string]$Padrao = '') {
    $doProcesso = [Environment]::GetEnvironmentVariable($Nome, 'Process')
    if ($doProcesso -and $doProcesso.Trim()) { return $doProcesso.Trim() }
    if ($doArquivo.ContainsKey($Nome) -and $doArquivo[$Nome].Trim()) { return $doArquivo[$Nome].Trim() }
    return $Padrao
}

# Expande %VAR% pelo ambiente do terminal e pelo .env (como o _expandir do src/config.py).
function Expand-Variaveis([string]$Valor, [string]$Nome) {
    return [regex]::Replace($Valor, '%([^%]+)%', {
        param($achado)
        $resolvido = Get-Valor $achado.Groups[1].Value
        if (-not $resolvido) { throw "${Nome}: variavel %$($achado.Groups[1].Value)% indefinida" }
        return $resolvido
    })
}

function Resolve-Caminho([string]$Valor, [string]$Nome) {
    $caminho = Expand-Variaveis $Valor $Nome
    if (-not [IO.Path]::IsPathRooted($caminho)) { $caminho = Join-Path $implement $caminho }
    return [IO.Path]::GetFullPath($caminho)
}

function Assert-Configuracao {
    $persistencia = Get-Valor 'AQUAGRAPH_PERSISTENCIA' 'postgres'
    if ($persistencia -ne 'postgres') {
        throw "AQUAGRAPH_PERSISTENCIA=$persistencia recusado: processos separados so compartilham estado no PostgreSQL (use postgres)."
    }
    if ($doArquivo.ContainsKey('AQUAGRAPH_DB_PAPEL') -and $doArquivo['AQUAGRAPH_DB_PAPEL'].Trim()) {
        throw "AQUAGRAPH_DB_PAPEL definido em $arquivoEnv recusado: o papel e definido por processo pelo lancador (remova a linha)."
    }
    $pgpass = Get-Valor 'PGPASSFILE'
    if ($pgpass) {
        $pgpass = Resolve-Caminho $pgpass 'PGPASSFILE'
    } else {
        $pgpass = Join-Path $env:LOCALAPPDATA ('AquaGraph\PostgreSQL-17.11-5\' + $pgpassProcessos)
    }
    $nome = Split-Path -Leaf $pgpass
    if ($nome -ieq $pgpassDoSetup) {
        throw "PGPASSFILE aponta para o $pgpassDoSetup do setup, que tem a senha do superusuario; os processos usam $pgpassProcessos (DEC-026, item 4)."
    }
    if ($nome -ine $pgpassProcessos) {
        throw "PGPASSFILE deve ser o $pgpassProcessos (DEC-026, item 4); recebido: $nome"
    }
    if (-not (Test-Path -LiteralPath $pgpass -PathType Leaf)) {
        throw "$pgpassProcessos nao encontrado em $pgpass; execute tools\postgres_dev.ps1 -Action PrepararAcessos."
    }
    if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { throw "Python nao encontrado: $Python" }
    $versao = (& $Python --version | Out-String).Trim()
    if ($versao -notmatch '^Python 3\.12\.') { throw "Python 3.12 exigido (DEC-025); $Python e '$versao'." }
    $dados = Resolve-Caminho (Get-Valor 'AQUAGRAPH_DIR_DADOS' '%LOCALAPPDATA%\AquaGraph\dados') 'AQUAGRAPH_DIR_DADOS'
    return @{ Pgpass = $pgpass; Dados = $dados }
}

# Variaveis que o lancador define em cada processo; $null remove a variavel do ambiente do processo.
function Get-AmbienteDoProcesso($Definicao, $Configuracao) {
    return [ordered]@{
        PYTHONUTF8           = '1'
        PGPASSFILE           = $Configuracao.Pgpass
        AQUAGRAPH_DB_USUARIO = $Definicao.Usuario
        AQUAGRAPH_DB_PAPEL   = $Definicao.Papel
    }
}

function Get-ArquivoEstado($Configuracao, [string]$Nome) { return Join-Path $Configuracao.Dados "run\$Nome.json" }
function Get-ArquivoLog($Configuracao, [string]$Nome) { return Join-Path $Configuracao.Dados "logs\lancador-$Nome.log" }

# Processo registrado e ainda vivo (mesmo PID e mesmo instante de inicio: PID reaproveitado nao conta).
function Get-ProcessoAtivo($Configuracao, [string]$Nome) {
    $arquivo = Get-ArquivoEstado $Configuracao $Nome
    if (-not (Test-Path -LiteralPath $arquivo -PathType Leaf)) { return $null }
    $registro = Get-Content -Raw -LiteralPath $arquivo | ConvertFrom-Json
    $processo = Get-Process -Id ([int]$registro.pid) -ErrorAction SilentlyContinue
    if ($processo -and $processo.StartTime.ToUniversalTime().ToString('o') -eq $registro.inicio) {
        return @{ Processo = $processo; Registro = $registro }
    }
    Remove-Item -LiteralPath $arquivo -Force
    return $null
}

function Format-Argumento([string]$Valor) {
    if ($Valor -match '[\s"]') { return '"' + $Valor.Replace('"', '\"') + '"' }
    return $Valor
}

function Write-Log([string]$Arquivo, [string]$Texto) {
    $utf8 = New-Object System.Text.UTF8Encoding($false)
    [IO.File]::AppendAllText($Arquivo, $Texto + [Environment]::NewLine, $utf8)
}

function Start-Componente([string]$Nome, $Configuracao) {
    $ativo = Get-ProcessoAtivo $Configuracao $Nome
    if ($ativo) {
        Write-Host ("{0}: ja ativo (PID {1}); nada a fazer." -f $Nome, $ativo.Registro.pid)
        return $true
    }
    $definicao = $definicoes[$Nome]
    $log = Get-ArquivoLog $Configuracao $Nome
    $estado = Get-ArquivoEstado $Configuracao $Nome
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $log), (Split-Path -Parent $estado) | Out-Null
    $ambiente = Get-AmbienteDoProcesso $definicao $Configuracao
    $papel = if ($definicao.Papel) { $definicao.Papel } else { 'nenhum' }
    Write-Log $log ("=== {0} lancador: iniciando {1} (usuario {2}, papel {3}) ===" -f (Get-Date).ToUniversalTime().ToString('o'), $Nome, $definicao.Usuario, $papel)
    $comando = (@($Python) + $definicao.Argumentos | ForEach-Object { Format-Argumento $_ }) -join ' '
    $info = New-Object System.Diagnostics.ProcessStartInfo
    $info.FileName = Join-Path $env:SystemRoot 'System32\cmd.exe'
    $info.Arguments = '/d /s /c "' + $comando + ' 1>>' + (Format-Argumento $log) + ' 2>&1"'
    $info.WorkingDirectory = $implement
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    foreach ($chave in $ambiente.Keys) {
        if ($null -eq $ambiente[$chave]) { $info.EnvironmentVariables.Remove($chave) }
        else { $info.EnvironmentVariables[$chave] = [string]$ambiente[$chave] }
    }
    $processo = [System.Diagnostics.Process]::Start($info)
    if ($processo.WaitForExit($EsperaS * 1000)) {
        Write-Host ("{0}: saiu durante a partida (codigo {1}); fim de {2}:" -f $Nome, $processo.ExitCode, $log)
        Get-Content -LiteralPath $log -Tail 15 | ForEach-Object { Write-Host ("  " + $_) }
        return $false
    }
    $registro = [ordered]@{
        componente = $Nome
        pid        = $processo.Id
        inicio     = $processo.StartTime.ToUniversalTime().ToString('o')
        usuario    = $definicao.Usuario
        papel      = $definicao.Papel
        log        = $log
    }
    $utf8 = New-Object System.Text.UTF8Encoding($false)
    [IO.File]::WriteAllText($estado, ($registro | ConvertTo-Json), $utf8)
    Write-Host ("{0}: iniciado (PID {1}; usuario {2}, papel {3}); log {4}" -f $Nome, $processo.Id, $definicao.Usuario, $papel, $log)
    return $true
}

function Stop-Componente([string]$Nome, $Configuracao) {
    $ativo = Get-ProcessoAtivo $Configuracao $Nome
    if (-not $ativo) {
        Write-Host ("{0}: parado; nada a fazer." -f $Nome)
        return $true
    }
    $id = [int]$ativo.Registro.pid
    & taskkill.exe /PID $id /T /F *> $null
    $parou = $ativo.Processo.WaitForExit($EsperaS * 2000)
    if (-not $parou) {
        Write-Host ("{0}: nao parou (PID {1})." -f $Nome, $id)
        return $false
    }
    Remove-Item -LiteralPath (Get-ArquivoEstado $Configuracao $Nome) -Force
    Write-Log (Get-ArquivoLog $Configuracao $Nome) ("=== {0} lancador: {1} parado (PID {2}) ===" -f (Get-Date).ToUniversalTime().ToString('o'), $Nome, $id)
    Write-Host ("{0}: parado (PID {1})." -f $Nome, $id)
    return $true
}

function Show-Componente([string]$Nome, $Configuracao) {
    $ativo = Get-ProcessoAtivo $Configuracao $Nome
    if ($ativo) {
        Write-Host ("{0}: ativo (PID {1}, desde {2}); log {3}" -f $Nome, $ativo.Registro.pid, $ativo.Registro.inicio, $ativo.Registro.log)
    } else {
        Write-Host ("{0}: parado" -f $Nome)
    }
    return $true
}

# Componente app: so existe a partir da TUI-02.
function Test-AppDisponivel { return (Test-Path -LiteralPath (Join-Path $implement $scriptApp) -PathType Leaf) }

$configuracao = Assert-Configuracao
$nomes = if ($Componente -eq 'todos') { @($definicoes.Keys) } else { @($Componente) }
if ($Acao -eq 'Parar') { [array]::Reverse($nomes) }

if ($PrimeiroPlano) {
    if ($Acao -ne 'Iniciar' -or $Componente -eq 'todos') { throw '-PrimeiroPlano so vale com -Acao Iniciar e um componente.' }
    if ($Componente -eq 'app' -and -not (Test-AppDisponivel)) { throw "$scriptApp ainda nao existe (nasce na TUI-02)." }
    $definicao = $definicoes[$Componente]
    $ambiente = Get-AmbienteDoProcesso $definicao $configuracao
    $anteriores = @{}
    foreach ($chave in $ambiente.Keys) {
        $anteriores[$chave] = [Environment]::GetEnvironmentVariable($chave, 'Process')
        [Environment]::SetEnvironmentVariable($chave, $ambiente[$chave], 'Process')
    }
    Push-Location -LiteralPath $implement
    try {
        $argumentos = $definicao.Argumentos
        & $Python @argumentos
        $codigo = $LASTEXITCODE
    } finally {
        Pop-Location
        foreach ($chave in $anteriores.Keys) { [Environment]::SetEnvironmentVariable($chave, $anteriores[$chave], 'Process') }
    }
    exit $codigo
}

$ok = $true
foreach ($nome in $nomes) {
    if ($nome -eq 'app' -and $Acao -eq 'Iniciar' -and -not (Test-AppDisponivel)) {
        $mensagem = "app: $scriptApp ainda nao existe (nasce na TUI-02)"
        if ($Componente -eq 'app') { Write-Host "$mensagem; nada iniciado."; $ok = $false }
        else { Write-Warning "$mensagem; pulado." }
        continue
    }
    switch ($Acao) {
        'Iniciar' { $resultado = Start-Componente $nome $configuracao }
        'Parar'   { $resultado = Stop-Componente $nome $configuracao }
        'Status'  { $resultado = Show-Componente $nome $configuracao }
    }
    if (-not $resultado) { $ok = $false }
}
if ($ok) { exit 0 } else { exit 1 }
