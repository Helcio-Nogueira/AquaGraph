<#
AquaGraph - demonstracao visual completa (perfil demo, DEC-054).
Sobe o Web App sem PostgreSQL, worker nem Ollama, so em 127.0.0.1.
Uso (a partir de implement/):
  .\tools\demo.ps1                      # 1 amostra a cada 5 s, painel do operador ligado
  .\tools\demo.ps1 -SegundosPorAmostra 60 -SemOperador
#>
[CmdletBinding()]
param(
    [int]$SegundosPorAmostra = 5,
    [int]$Porta = 8501,
    [switch]$SemOperador,
    [switch]$SemNavegador
)
$ErrorActionPreference = 'Stop'
$implement = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $implement
$python = Join-Path $env:USERPROFILE '.venvs\aquagraph\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw "venv nao encontrado em $python (ver PROJECT_STATE.md, secao 3)" }

$env:AQUAGRAPH_PERSISTENCIA = 'demo'
$env:AQUAGRAPH_DEMO_S_POR_AMOSTRA = "$SegundosPorAmostra"
$env:AQUAGRAPH_MODO_OPERADOR = $(if ($SemOperador) { '0' } else { '1' })
$env:AQUAGRAPH_ASSISTENTE_HABILITADO = '1'
$env:PYTHONUTF8 = '1'

$url = "http://127.0.0.1:$Porta"
Write-Output "AquaGraph (modo demonstracao) em $url  -  Ctrl+C para encerrar"
if (-not $SemNavegador) {
    Start-Job -ScriptBlock { param($u) Start-Sleep -Seconds 4; Start-Process $u } -ArgumentList $url | Out-Null
}
& $python -B -m streamlit run src/ui/app.py --server.address 127.0.0.1 --server.port $Porta --server.headless true --browser.gatherUsageStats false
