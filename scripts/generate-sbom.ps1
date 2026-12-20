#Requires -Version 5.1
<#
.SYNOPSIS
  Gera artefatos SBOM CycloneDX (JSON) para o backend (Python) e frontend (Node.js).
#>
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$Raiz = Split-Path $PSScriptRoot -Parent
$DiretorioSbom = Join-Path $Raiz 'artifacts\sbom'

if (-not (Test-Path $DiretorioSbom)) {
    New-Item -ItemType Directory -Path $DiretorioSbom -Force | Out-Null
}

$SbomBackend = Join-Path $DiretorioSbom 'sbom-backend.cdx.json'
$SbomFrontend = Join-Path $DiretorioSbom 'sbom-frontend.cdx.json'

# 1. Backend SBOM via pip-audit
$PipAuditVenv = Join-Path $Raiz 'backend\.venv\Scripts\pip-audit.exe'
$PipAuditCmd = if (Test-Path $PipAuditVenv) {
    $PipAuditVenv
} elseif (Get-Command 'pip-audit' -ErrorAction SilentlyContinue) {
    (Get-Command 'pip-audit').Source
} else {
    throw 'pip-audit nao encontrado em backend\.venv\Scripts\pip-audit.exe nem no PATH.'
}

if (Test-Path $SbomBackend) {
    Remove-Item $SbomBackend -Force
}

Write-Host 'Gerando SBOM CycloneDX do backend...'
& $PipAuditCmd --skip-editable --format cyclonedx-json --output $SbomBackend
if ($LASTEXITCODE -ne 0 -and -not (Test-Path $SbomBackend)) {
    throw "Falha ao gerar SBOM do backend com pip-audit (codigo $LASTEXITCODE)."
}

# 2. Frontend SBOM via @cyclonedx/cyclonedx-npm
if (Test-Path $SbomFrontend) {
    Remove-Item $SbomFrontend -Force
}

$DiretorioFrontend = Join-Path $Raiz 'frontend'
Write-Host 'Gerando SBOM CycloneDX do frontend...'
Push-Location $DiretorioFrontend
try {
    & npx --yes '@cyclonedx/cyclonedx-npm' --omit dev --spec-version 1.5 --output-format JSON --output-file '../artifacts/sbom/sbom-frontend.cdx.json'
    if ($LASTEXITCODE -ne 0) {
        throw "Falha ao gerar SBOM do frontend com @cyclonedx/cyclonedx-npm (codigo $LASTEXITCODE)."
    }
} finally {
    Pop-Location
}

# 3. Validacao dos artefatos gerados
foreach ($Arquivo in @($SbomBackend, $SbomFrontend)) {
    if (-not (Test-Path $Arquivo)) {
        throw "Arquivo SBOM nao foi gerado: $Arquivo"
    }
    $Item = Get-Item $Arquivo
    if ($Item.Length -le 0) {
        throw "Arquivo SBOM gerado esta vazio: $Arquivo"
    }
    $Json = Get-Content $Arquivo -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($Json.bomFormat -ne 'CycloneDX') {
        throw "Arquivo SBOM invalido (bomFormat != CycloneDX): $Arquivo"
    }
}

$InfoBackend = Get-Item $SbomBackend
$InfoFrontend = Get-Item $SbomFrontend
Write-Host ''
Write-Host '=== Resumo SBOM CycloneDX ==='
Write-Host ("Backend : {0} ({1} bytes)" -f $InfoBackend.FullName, $InfoBackend.Length)
Write-Host ("Frontend: {0} ({1} bytes)" -f $InfoFrontend.FullName, $InfoFrontend.Length)
