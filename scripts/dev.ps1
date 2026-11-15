#Requires -Version 5.1
[CmdletBinding()]
param([switch]$SeedAdmin, [switch]$SkipDocker)

$Raiz = Split-Path $PSScriptRoot -Parent
if (-not $SkipDocker) {
    $args = @()
    if ($SeedAdmin) { $args += '-SeedAdmin' }
    & (Join-Path $PSScriptRoot 'dev-up.ps1') @args
}

$Backend = Join-Path $Raiz 'backend'
$Frontend = Join-Path $Raiz 'frontend'
if (-not (Test-Path (Join-Path $Frontend 'node_modules'))) {
    Push-Location $Frontend
    npm ci
    Pop-Location
}

$Uvicorn = Join-Path $Backend '.venv\Scripts\uvicorn.exe'
Start-Process powershell -ArgumentList '-NoExit', '-Command', "Set-Location '$Backend'; & '$Uvicorn' app.main:create_app --factory --host 127.0.0.1 --port 8000 --reload"
Start-Process powershell -ArgumentList '-NoExit', '-Command', "Set-Location '$Frontend'; if (-not (Test-Path '.env')) { Copy-Item '.env.example' '.env' }; npm run dev"