---
titulo: seed-admin exige SGA_ADMIN_* no ambiente do processo
tags: cli dotenv backend
data: 2026-11-15
tipo: dificuldade
---

## Solução

Usar `.\scripts\dev-up.ps1 -SeedAdmin` ou carregar `.env` no processo antes de `python -m app.cli seed-admin`.