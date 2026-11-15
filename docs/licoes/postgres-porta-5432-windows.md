---
titulo: Docker Postgres falha bind na 5432 no Windows
tags: postgres docker windows porta
data: 2026-11-15
tipo: dificuldade
---

## Solução

`POSTGRES_PORT=5433` no `.env` e `DATABASE_URL` com `:5433`. Ver `.env.example` e `docs/DEV.md`.