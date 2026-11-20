#Requires -Version 5.1
[CmdletBinding()]
param([switch]$SeedAdmin, [switch]$SkipDocker)

$ErrorActionPreference = 'Stop'
$Raiz = Split-Path $PSScriptRoot -Parent
Set-Location $Raiz

function Import-DotEnv([string]$Caminho) {
    if (-not (Test-Path $Caminho)) { return }
    Get-Content $Caminho | ForEach-Object {
        if ($_ -match '^\s*([^#][^=]+)=(.*)$') {
            $n = $matches[1].Trim()
            $v = $matches[2].Trim().Trim('"').Trim("'")
            [Environment]::SetEnvironmentVariable($n, $v, 'Process')
        }
    }
}

if (-not (Test-Path '.env')) {
    Copy-Item '.env.example' '.env'
    Write-Warning 'Criado .env a partir do exemplo. Ajuste senhas antes de produção.'
}

Import-DotEnv (Join-Path $Raiz '.env')
docker compose up -d --wait

$py = Join-Path $Raiz 'backend\.venv\Scripts\python.exe'
$pip = Join-Path $Raiz 'backend\.venv\Scripts\pip.exe'
if (-not (Test-Path $py)) {
    Push-Location (Join-Path $Raiz 'backend')
    python -m venv .venv
    & $pip install -e '.[dev]'
    Pop-Location
}

& (Join-Path $Raiz 'scripts\flyway-migrate.ps1')
Push-Location (Join-Path $Raiz 'backend')
if ($SeedAdmin) { & $py -m app.cli seed-admin }
Pop-Location