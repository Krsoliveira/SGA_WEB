#Requires -Version 5.1
[CmdletBinding()]
param(
    [switch]$SeedAdmin,
    [switch]$SkipDocker,
    [switch]$CleanUploads,
    [switch]$InPlace,
    [ValidateSet('api', 'front')]
    [string]$Servico = 'api'
)

$Raiz = Split-Path $PSScriptRoot -Parent
if (-not $SkipDocker) {
    $devUpArgs = @{}
    if ($SeedAdmin) { $devUpArgs['SeedAdmin'] = $true }
    if ($CleanUploads) { $devUpArgs['CleanUploads'] = $true }
    & (Join-Path $PSScriptRoot 'dev-up.ps1') @devUpArgs
} elseif ($SeedAdmin -or $CleanUploads) {
    $devUpArgs = @{ SkipDocker = $true }
    if ($SeedAdmin) { $devUpArgs['SeedAdmin'] = $true }
    if ($CleanUploads) { $devUpArgs['CleanUploads'] = $true }
    & (Join-Path $PSScriptRoot 'dev-up.ps1') @devUpArgs
}

$Backend = Join-Path $Raiz 'backend'
$Frontend = Join-Path $Raiz 'frontend'
if (-not (Test-Path (Join-Path $Frontend 'node_modules'))) {
    Push-Location $Frontend
    npm ci
    Pop-Location
}

$Uvicorn = Join-Path $Backend '.venv\Scripts\uvicorn.exe'
$comandoApi = "Set-Location '$Backend'; & '$Uvicorn' app.main:create_app --factory --host 127.0.0.1 --port 8000 --reload --reload-dir app"
$comandoFront = @"
Set-Location '$Frontend'
if (-not (Test-Path '.env')) { Copy-Item '.env.example' '.env' }
npm run dev
"@ -replace "`r?`n", '; '

if ($InPlace) {
    if ($Servico -eq 'front') {
        Write-Host 'SGA frontend — http://localhost:5173/ (Ctrl+C para encerrar)' -ForegroundColor Cyan
        Push-Location $Frontend
        if (-not (Test-Path '.env')) { Copy-Item '.env.example' '.env' }
        npm run dev
        Pop-Location
        return
    }

    Write-Host @"

SGA — modo integrado ao Terminal do Cursor (-InPlace)
  Outra aba:  .\scripts\dev.ps1 -InPlace -SkipDocker -Servico front
  API:        http://127.0.0.1:8000/api/v1/health
  Interface:  http://localhost:5173/

"@ -ForegroundColor DarkGray
    Write-Host 'SGA API — Ctrl+C para encerrar' -ForegroundColor Cyan
    Push-Location $Backend
    & $Uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000 --reload --reload-dir app
    Pop-Location
    return
}

Start-Process powershell -ArgumentList '-NoExit', '-Command', $comandoApi
Start-Process powershell -ArgumentList '-NoExit', '-Command', $comandoFront