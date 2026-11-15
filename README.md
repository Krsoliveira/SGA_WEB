# SGA — Sistema de Gestão de Auditorias

Plataforma corporativa para auditorias operacionais baseadas em POPs, fluxo hierárquico de revisão, evidências e relatório em PDF.

## Stack atual (ADR-0001)

| Camada | Tecnologia |
|--------|------------|
| API | Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic |
| Banco | PostgreSQL 17 (Docker local) |
| Interface | React 19, TypeScript, Vite, MUI, TanStack Query |
| PDF | ReportLab (backend) |
| CI | GitHub Actions (`.github/workflows/ci.yml`) |

**Legado:** `app.py` / templates Flask + SQL Server na raiz — não usar para desenvolvimento novo até remoção planejada.

## Documentação

- **Regras do projeto:** [`AGENTS.md`](./AGENTS.md) na raiz (quando versionado) + guias em `docs/`
- **Índice:** [`docs/README.md`](./docs/README.md)
- **Rodar localmente:** [`docs/DEV.md`](./docs/DEV.md)
- **Issues, PR e CI:** [`docs/processo-entrega.md`](./docs/processo-entrega.md)
- **Arquitetura e SOLID:** [`docs/arquitetura-e-principios.md`](./docs/arquitetura-e-principios.md)
- **ADRs:** [`docs/adr/`](./docs/adr/)
- **Design system:** [`docs/design-system.md`](./docs/design-system.md)

## Início rápido (Windows)

```powershell
copy .env.example .env
# Ajuste senhas e JWT; no Windows use POSTGRES_PORT=5433 se 5432 falhar
.\scripts\dev.ps1 -SeedAdmin
```

- UI: http://localhost:5173/
- API: http://127.0.0.1:8000/api/v1/docs

## Entregas

Trabalho alinhado por **GitHub Issues** — ver [`docs/processo-entrega.md`](./docs/processo-entrega.md).

## Licença

MIT.