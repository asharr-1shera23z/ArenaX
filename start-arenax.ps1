param([int]$ApiPort = 8001, [int]$WebPort = 5173, [switch]$Open)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$apiAddress = "http://127.0.0.1:$ApiPort"
$webAddress = "http://127.0.0.1:$WebPort"
if ($ApiPort -eq $WebPort) { throw 'Choose distinct API and web ports.' }
$python = Join-Path $root '.venv\Scripts\python.exe'
$front = Join-Path $root 'frontend'
$vite = Join-Path $front 'node_modules\vite\bin\vite.js'
if (!(Test-Path -LiteralPath $python) -or !(Test-Path -LiteralPath $vite)) {
    throw 'Install the backend requirements and run npm ci --prefix frontend first.'
}
$service = Get-Service -Name MongoDB -ErrorAction SilentlyContinue
if ($service -and $service.Status -ne 'Running') {
    Start-Service -Name MongoDB
}
$oldTarget = $env:ARENAX_API_TARGET
$managedApi = $null
try {
    $env:ARENAX_API_TARGET = $apiAddress
    if (Get-NetTCPConnection -LocalPort $WebPort -State Listen -ErrorAction SilentlyContinue) {
        throw "Port $WebPort already has a listener. Choose a different -WebPort."
    }
    if (!(Get-NetTCPConnection -LocalPort $ApiPort -State Listen -ErrorAction SilentlyContinue)) {
        $privateLogs = Join-Path $root 'evidence'
        New-Item -ItemType Directory -Force -Path $privateLogs | Out-Null
        $managedApi = Start-Process -FilePath $python -WorkingDirectory $root -ArgumentList @(
            '-m', 'uvicorn', 'backend.main:app', '--host', '127.0.0.1', '--port', "$ApiPort", '--no-access-log'
        ) -RedirectStandardOutput (Join-Path $privateLogs 'fullstack-start.stdout.log') `
          -RedirectStandardError (Join-Path $privateLogs 'fullstack-start.stderr.log') -WindowStyle Hidden -PassThru
    }
    $probe = $null
    for ($attempt=0; $attempt -lt 12; $attempt++) {
        try {
            $probe = Invoke-RestMethod "$apiAddress/api/v1/health" -TimeoutSec 12
            break
        } catch {
            if ($managedApi -and $managedApi.HasExited) { throw 'ArenaX API startup failed. Check the private evidence log.' }
            Start-Sleep -Milliseconds 500
        }
    }
    if ($probe.oracle -ne 'up' -or $probe.mongodb -ne 'up') { throw 'ArenaX could not connect to both databases.' }
    Write-Host "ArenaX $webAddress"
    Write-Host "FastAPI $apiAddress/docs"
    Push-Location -LiteralPath $front
    try {
        $node = (Get-Command node.exe).Source
        $flags = @('node_modules/vite/bin/vite.js','--host','127.0.0.1','--port',"$WebPort",'--strictPort')
        if ($Open) { $flags += '--open' }
        & $node @flags
        if ($LASTEXITCODE) { throw "Vite exited with code $LASTEXITCODE." }
    } finally {
        Pop-Location
    }
} finally {
    $env:ARENAX_API_TARGET = $oldTarget
    if ($managedApi -and !$managedApi.HasExited) { Stop-Process -InputObject $managedApi }
}
