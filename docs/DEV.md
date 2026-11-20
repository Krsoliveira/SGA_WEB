# Desenvolvimento local — SGA

## Pré-requisitos

- Docker Desktop (PostgreSQL 17 via Compose)
- Python 3.12+ (3.13 no CI)
- Node.js 24 LTS e `npm ci` no `frontend/`

## Configuração inicial

```powershell
copy .env.example .env
.\scripts\dev.ps1 -SeedAdmin
```

Ajuste senhas e `JWT_SECRET_KEY` (mín. 32 caracteres). No Windows, se a porta 5432 falhar, use `POSTGRES_PORT=5433` no `.env`.

### Terminal do Cursor (sem janelas externas)

O `dev.ps1` padrão abre PowerShell fora do editor. Dentro do Cursor, use **duas abas**:

```powershell
# Aba 1 — infra (uma vez) + API (fica rodando)
.\scripts\dev.ps1 -InPlace -SeedAdmin

# Aba 2 — front (fica rodando; pule Docker se a aba 1 já subiu o Postgres)
.\scripts\dev.ps1 -InPlace -SkipDocker -Servico front

Só rodar seed admin (Postgres já no ar):

```powershell
.\scripts\dev-up.ps1 -SeedAdmin -SkipDocker
```
```

## URLs

| Serviço | URL |
|---------|-----|
| Interface | http://localhost:5173/ |
| API | http://127.0.0.1:8000 |
| OpenAPI | http://127.0.0.1:8000/api/v1/docs |

O frontend usa proxy Vite (`/api` → backend). Ver `frontend/.env.example`.

## Verificação antes de PR

```powershell
ruff check backend
ruff format --check backend
pytest backend/tests
npm --prefix frontend ci
npm --prefix frontend run typecheck
npm --prefix frontend run lint
npm --prefix frontend test -- --run
npm --prefix frontend run build
```

O workflow `.github/workflows/ci.yml` executa o equivalente no GitHub Actions.

## Migrações

**Flyway** — scripts em `backend/flyway/sql/`. O `dev-up` chama `scripts/flyway-migrate.ps1` (imagem `flyway/flyway:10-alpine`). Regras: [`migracoes-flyway.md`](./migracoes-flyway.md).

### Banco local que ainda usava Alembic

Com schema equivalente ao `V001`, você pode migrar o histórico sem recriar dados:

```powershell
docker run --rm `
  -v "${PWD}/backend/flyway/sql:/flyway/sql" `
  -v "${PWD}/backend/flyway/flyway.conf:/flyway/conf/flyway.conf" `
  -e FLYWAY_URL=jdbc:postgresql://host.docker.internal:5433/sga_db `
  -e FLYWAY_USER=sga_app `
  -e FLYWAY_PASSWORD=<sua senha do .env> `
  flyway/flyway:10-alpine baseline -baselineVersion=1
```

Para ambiente descartável: `docker compose down -v` e `.\scripts\dev-up.ps1` (banco vazio + `V001`).