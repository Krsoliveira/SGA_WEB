# Arquitetura e princípios — SGA

**Clean Architecture:** regras de negócio no centro; HTTP, ORM e arquivos nas bordas. Detalhes normativos em [ADRs](./adr/).

## Backend — anéis

| Anel | Pasta | Responsabilidade | Proibido |
|------|-------|------------------|----------|
| **Domain** | `domain/` | Enums, políticas, **cálculos puros** (`domain/metricas/`) | SQL, HTTP, `Session`, FastAPI |
| **Application** | `services/` | Casos de uso: ler → validar (domain) → mutar → persistir → auditar | Regra de negócio nova sem extrair ao domain |
| **Interface** | `api/v1/`, `schemas/` | HTTP, DTOs, auth deps | SQL, transição de estado, cálculos |
| **Infrastructure** | `repositories/`, `models/`, `pdf/` | SQLAlchemy, PDF, filesystem | Regra de negócio, `print` em repo |

Ordem em **escrita** (inegociável): carregar → validar/autorizar (domain) → mutar → persistir → trilha.

## Domain e métricas

Regras de **nota**, **plano de ação**, **comparativo** e **reincidência** ficam segregadas conforme [`arquitetura-dominio-e-calculos.md`](./arquitetura-dominio-e-calculos.md) e [ADR-0007](./adr/ADR-0007-clean-architecture-calculos-dominio.md). A spec funcional está em [`especificacao-metricas-plano-acao-comparativo.md`](./especificacao-metricas-plano-acao-comparativo.md).

## Migrações

DDL e versionamento: **Flyway** — [`migracoes-flyway.md`](./migracoes-flyway.md), [ADR-0006](./adr/ADR-0006-migracoes-banco-flyway.md). Modelos SQLAlchemy seguem o schema aplicado pelos `V…sql`.

## Frontend

`pages/`, `components/`, `api/`, `auth/`, `theme.ts`. Autorização e **valores calculados oficiais** somente no servidor.

## SOLID (review)

| Princípio | No SGA |
|-----------|--------|
| **S** | Um módulo de domain por família de regra; service não vira “god class”. |
| **O** | Estender penalidades/comparativo por funções novas em `domain/metricas/`, não ramos em router. |
| **L** | Contratos de saída de domain estáveis; subtipos não quebram pré-condições. |
| **I** | Repositórios pequenos; não expor métodos “só para um caso” sem necessidade. |
| **D** | Services orquestram ports (repos); domain não importa `app.models`. |

Contrato `/api/v1` só cresce; quebra exige `/v2`. Critério adicional: skill `design-de-codigo` (`claude-config`).