# Arquitetura e princípios — SGA

Clean Architecture: regras de negócio no centro; HTTP e banco nas bordas. Detalhes normativos de domínio e segurança estão nos [ADRs](./adr/).

## Backend

| Anel | Pasta | Responsabilidade |
|------|-------|------------------|
| Domain | `domain/` | Enums, políticas, máquinas de estado sem I/O |
| Application | `services/` | Casos de uso (ler → validar → mutar → persistir → auditar) |
| Interface | `api/v1/`, `schemas/` | HTTP e DTOs |
| Infrastructure | `repositories/`, `models/`, `pdf/` | SQLAlchemy, arquivos |

## Frontend

`pages/`, `components/`, `api/`, `auth/`, `theme.ts`. Autorização e estado autoritativo **somente no servidor**.

## SOLID

Critério de revisão quando o código acopla camadas — ver skill `design-de-codigo` (`claude-config`). Contrato `/api/v1` só cresce; quebra exige `/v2`.