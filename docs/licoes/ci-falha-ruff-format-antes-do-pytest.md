---
titulo: CI falha em ruff format --check e pula os testes com PostgreSQL
tags: ci github-actions ruff format backend windows
issue: "#1"
data: 2026-11-15
tipo: dificuldade
---

## Contexto

Pull request [#1](https://github.com/Krsoliveira/sga-web-flask/pull/1) na branch `docs/processo-governanca`. O workflow `.github/workflows/ci.yml` executa, em sequência, lint (Ruff), `ruff format --check`, mypy, pip-audit e só então o job **Migrações e Testes Reais** (pytest + Alembic no Postgres 17).

## O que NÃO funcionou

`ruff format --check backend` retornou exit code 1 em quatro arquivos (`auditorias.py` router/schema, `pdf_service.py`, `tests/helpers.py`) por falta de linha final ou formatação inconsistente (comum ao editar no Windows sem rodar o formatador antes do push).

O job de pytest **nem chegou a executar** (`needs: qualidade-e-seguranca`), o que parecia “dois testes falhando” na interface do GitHub, mas era **duas execuções do workflow** parando no mesmo lint.

## Solução / decisão

Rodar localmente antes do push:

```powershell
ruff format backend
ruff format --check backend
ruff check backend
```

Correção aplicada no commit `3073902` (`style(backend): aplica Ruff Format nos arquivos sinalizados pelo CI`).

## Como aplicar

Incluir `ruff format backend` e `ruff format --check backend` na rotina de pré-PR (já listados em `docs/DEV.md` e `AGENTS.md` §5). Se o CI falhar só em format, não investigar pytest até o job de qualidade passar.

## Teste / prevenção

O CI já bloqueia merge; opcionalmente adicionar hook local (`pre-commit` com `ruff format`) em chore futuro. Não replicar esta lição em `ia-memory` global — é específica do pipeline deste repositório com job encadeado.