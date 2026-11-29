# Lições do projeto SGA

| Tags | Arquivo | Resumo |
|------|---------|--------|
| `postgres windows docker porta` | [postgres-porta-5432-windows.md](./postgres-porta-5432-windows.md) | Porta 5432 no Windows → use 5433 |
| `cli seed-admin dotenv` | [seed-admin-exige-variaveis-no-processo.md](./seed-admin-exige-variaveis-no-processo.md) | CLI lê `os.environ` para SGA_ADMIN_* |
| `documentacao readme legado` | [readme-desatualizado-stack-legada.md](./readme-desatualizado-stack-legada.md) | README Flask vs stack nova |
| `ci ruff format` | [ci-falha-ruff-format-antes-do-pytest.md](./ci-falha-ruff-format-antes-do-pytest.md) | `format --check` falha → pytest nem roda no CI |
| `github-actions gitleaks permissions` | [gitleaks-action-pull-requests-read.md](./gitleaks-action-pull-requests-read.md) | `gitleaks-action@v2` em `pull_request` exige `pull-requests: read` |
| `powershell splatting switch windows scripts` | [powershell-splatting-switch-hashtable.md](./powershell-splatting-switch-hashtable.md) | Splatting de switch em PS 5.1 exige hashtable `@{ Switch = $true }`, não array `@('-Switch')` |