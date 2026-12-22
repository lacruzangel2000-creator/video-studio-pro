$ErrorActionPreference = 'Stop'
# Instalación no interactiva para agente/CI en Windows.
# Uso:
#   powershell -ExecutionPolicy Bypass -File tools\windows_agent_install.ps1
# Opcional: $env:FLOW_INSTALL='S' para instalar conector Flow.

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host '== Video Studio Pro · instalación Windows (agente) =='
foreach ($cmd in @('node','npm','python','ffmpeg','ffprobe')) {
  if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) {
    throw "Falta dependencia requerida: $cmd"
  }
}

if (-not (Test-Path 'audio-pipeline\.venv\Scripts\python.exe')) {
  python -m venv 'audio-pipeline\.venv'
}
$py = Join-Path $Root 'audio-pipeline\.venv\Scripts\python.exe'
& $py -m pip install --upgrade pip --quiet
& $py -m pip install -r 'audio-pipeline\requirements.txt'
& $py -m pip install -r 'web-studio\requirements.txt'

Push-Location 'video-studio'
npm install --no-audit --no-fund
npx remotion browser ensure
Pop-Location

$env:CI = 'true'
& $py 'tools\setup_env.py'

if ($env:FLOW_INSTALL -eq 'S' -and (Get-Command git -ErrorAction SilentlyContinue)) {
  if (-not (Test-Path 'integrations\repos\google-flow-browser-mcp')) {
    git clone --depth 1 https://github.com/TMSSS05/google-flow-browser-mcp 'integrations\repos\google-flow-browser-mcp'
  }
  if (Test-Path 'integrations\repos\google-flow-browser-mcp\package.json') {
    Push-Location 'integrations\repos\google-flow-browser-mcp'
    npm install --no-audit --no-fund
    Pop-Location
  }
}

Write-Host 'OK. Inicia con: .\INICIAR_ESTUDIO.bat (o python tools\launch_studio.py)'
