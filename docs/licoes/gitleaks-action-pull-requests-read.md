---
titulo: gitleaks-action v2 falha com 403 em pull_request sem pull-requests read
tags: github-actions gitleaks ci permissions pull-request
issue: "#34"
data: 2026-11-27
tipo: dificuldade
---

## Contexto
Workflow `.github/workflows/ci.yml` com `permissions: { contents: read }` no topo e passo `gitleaks/gitleaks-action@v2` executando tanto em `push` quanto em `pull_request`.

## O que NÃO funcionou
No evento `push`, o Gitleaks varre o histórico local do `git` e passa apenas com `contents: read`. Porém, quando disparado por `pull_request`, a action consulta `GET /repos/{owner}/{repo}/pulls/{pull_number}/commits` na API do GitHub e falha com `403 Resource not accessible by integration`.

## Solução / decisão
Declarar `pull-requests: read` junto de `contents: read` no bloco `permissions:` do workflow.

## Como aplicar
Sempre que usar `gitleaks/gitleaks-action@v2` em workflow com gatilho `pull_request` e `permissions` restritas, incluir `pull-requests: read`.

## Teste / prevenção
Validar o check do workflow no evento `pull_request` (e não apenas no `push` da branch) antes do merge.
