# ADR-0008: Programa de refatoração do backend (SOLID, auth, DI proporcional)

- **Status:** Aceito (direção, 2026-11-18)
- **Auditoria:** [`../auditoria-backend-arquitetura-seguranca.md`](../auditoria-backend-arquitetura-seguranca.md)

## Contexto

O titular pediu alinhamento máximo a Clean Architecture, SOLID, menor privilégio, REST, injeção de dependências e DevSecOps. O backend atual já implementa boa parte disso (camadas, domínio de políticas, JWT, anti-IDOR, CI com pip-audit e mypy). Uma refatoração “total” com abstrações e polimorfismo em todas as camadas aumentaria complexidade sem ganho proporcional.

## Decisão

1. **Não** introduzir interfaces de repositório nem container IoC global sem segunda implementação real.
2. **Priorizar** refatorações mensuráveis: deps de papel em rotas (R1), fatiamento de services (R2), `domain/metricas/` (R3), Flyway + features (R4).
3. Manter **REST híbrido** com comandos de workflow (ADR-0002).
4. **DevSecOps:** manter pipeline atual; melhorias incrementais (pre-commit, CodeQL) via issues.
5. Toda refatoração **preserva** contrato `/api/v1` salvo ADR explícito.

## Consequências

- Roadmap claro para portfólio (disciplina sem over-engineering).
- PRs pequenos e reversíveis.
- Expectativa alinhada: “máxima abstração” = **domínio puro + defesa em profundidade**, não herança em massa.