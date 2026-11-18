# ADR-0001: Migração da stack para FastAPI, PostgreSQL e React (TypeScript + MUI)

- **Status:** Aceito
- **Data:** 2026-11-03

## Contexto

O SGA nasceu como um monólito em Python/Flask ([app.py](../../app.py) e [database.py](../../database.py)) renderizando templates Jinja2 com Bootstrap 5 via CDN e conectado a SQL Server via `pyodbc` (com resquícios de SQLite e pacotes desktop como `ttkthemes` em `requirements.txt`). O projeto apresentava ausência de validação tipada de contratos, falta de migrações versionadas, zero testes automatizados, acoplamento direto entre rotas HTML e ORM, e interface distante dos padrões corporativos modernos de acessibilidade (WCAG 2.2 AA), estados de tela e componentização.

## Alternativas consideradas

1. **Manter Flask 3 + Jinja2/HTMX + SQL Server:** menor mudança inicial de stack, porém mantém dependência de driver ODBC externo no SO/CI, acoplamento de renderização no servidor e maior esforço manual para contratos tipados, estados ricos de tabela/formulário e suíte moderna de testes de UI.
2. **FastAPI + SQLAlchemy 2 + Alembic + PostgreSQL no backend e SPA React + TypeScript + Vite + MUI no frontend:** separação explícita por API versionada (`/api/v1`), validação automática por Pydantic v2, OpenAPI nativo, banco leve para dev/CI em container (`postgres:17-alpine`) e ecossistema maduro de componentes acessíveis no frontend.

## Decisão

Adotar a **Alternativa 2**:
- **Backend:** FastAPI + Pydantic v2 + SQLAlchemy 2 + PostgreSQL 17. **Migrações:** Flyway desde [ADR-0006](./ADR-0006-migracoes-banco-flyway.md) (cutover a partir de Alembic legado no repositório).
- **Frontend:** SPA em React 19 + TypeScript + Vite + MUI + TanStack Query + Vitest.
- **Transição:** construir `backend/` e `frontend/` de forma limpa e testada em branches dedicadas, removendo o código Flask/Jinja2 legado apenas quando a paridade funcional e a suíte de testes estiverem comprovadas.

## Consequências

- **Positivas:** contratos `/api/v1` autodocumentados e validados no servidor; fim da dependência de ODBC Driver da Microsoft em dev/CI; suporte nativo a `TIMESTAMPTZ` (UTC) e `JSONB` no PostgreSQL; reuso direto das práticas e lições consolidadas de FastAPI/Alembic e React/MUI/Vitest.
- **Negativas / Cuidados:** exige manter dois processos em desenvolvimento (API e Vite) mais o container PostgreSQL; migrações (Flyway, [ADR-0006](./ADR-0006-migracoes-banco-flyway.md)) devem ser executadas em processo separado do `lifespan` do Uvicorn.

