---
titulo: Array splatting com string "-Switch" falha como argumento posicional no PowerShell 5.1
tags: powershell splatting switch windows scripts
issue: "#48"
data: 2026-11-29
tipo: dificuldade
---

## Contexto

O script `scripts/dev.ps1` repassava parâmetros switch (`-SeedAdmin`, `-SkipDocker`, `-CleanUploads`) para `scripts/dev-up.ps1` via splatting (`@devUpArgs`).

## O que NÃO funcionou

Montar um array de strings (`$devUpArgs = @(); $devUpArgs += '-SeedAdmin'`) e invocar `& dev-up.ps1 @devUpArgs`. No Windows PowerShell 5.1, o splatting de array (`@array`) passa cada elemento como **argumento posicional** (string literal `"-SeedAdmin"`), e como `dev-up.ps1` declara `[CmdletBinding()]` apenas com parâmetros `[switch]`, a execução falha com `PositionalParameterNotFound`.

## Solução / decisão

Usar **hashtable splatting** (`$devUpArgs = @{}; if ($SeedAdmin) { $devUpArgs['SeedAdmin'] = $true }`) ao invocar `& dev-up.ps1 @devUpArgs`. O hashtable liga explicitamente o nome da chave ao parâmetro `[switch]` do script chamado.

## Como aplicar

Sempre que um script PowerShell repassar switches ou parâmetros nomeados via `@args` para outro script com `[CmdletBinding()]`, inicializar `@args` como hashtable (`@{}`) com chaves sem o hífen (`@{ SeedAdmin = $true }`), nunca como array de strings (`@('-SeedAdmin')`).

## Teste / prevenção

Validar a execução de `scripts/dev.ps1` com `-SeedAdmin` e `-SkipDocker`, além da análise sintática via `[System.Management.Automation.Language.Parser]::ParseFile(...)`.
