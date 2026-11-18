#Requires -Version 5.1
<#
.SYNOPSIS
  Aplica migrações Flyway (V*.sql) no PostgreSQL local do Compose.
#>
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$Raiz = Split-Path $PSScriptRoot -Parent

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

Import-DotEnv (Join-Path $Raiz '.env')

$port = if ($env:POSTGRES_PORT) { $env:POSTGRES_PORT } else { '5432' }
$user = if ($env:POSTGRES_USER) { $env:POSTGRES_USER } else { 'sga_app' }
$db = if ($env:POSTGRES_DB) { $env:POSTGRES_DB } else { 'sga_db' }
$pass = $env:POSTGRES_PASSWORD
if (-not $pass) {
    throw 'Defina POSTGRES_PASSWORD no .env antes de rodar migrações.'
}

# Container Flyway no Windows precisa alcançar a porta publicada no host.
$hostAlvo = 'host.docker.internal'
$jdbc = "jdbc:postgresql://${hostAlvo}:${port}/${db}"
$flywaySql = Join-Path $Raiz 'backend\flyway\sql'
$flywayConf = Join-Path $Raiz 'backend\flyway\flyway.conf'

docker run --rm `
    -v "${flywaySql}:/flyway/sql" `
    -v "${flywayConf}:/flyway/conf/flyway.conf" `
    -e "FLYWAY_URL=$jdbc" `
    -e "FLYWAY_USER=$user" `
    -e "FLYWAY_PASSWORD=$pass" `
    flyway/flyway:10-alpine migrate