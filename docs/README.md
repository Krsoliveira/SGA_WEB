# Documentação do SGA

Índice da documentação versionada deste repositório. As regras normativas para desenvolvimento estão nos [ADRs](./adr/), em [`processo-entrega.md`](./processo-entrega.md) e, na raiz do clone, em `AGENTS.md` quando presente.

| Documento                                                            | Conteúdo                                                             |
| -------------------------------------------------------------------- | -------------------------------------------------------------------- |
| [DEV.md](./DEV.md)                                                   | Ambiente local: Docker, scripts, portas, login inicial               |
| [arquitetura-e-principios.md](./arquitetura-e-principios.md)         | Clean Architecture, SOLID e mapeamento para `backend/` e `frontend/` |
| [arquitetura-dominio-e-calculos.md](./arquitetura-dominio-e-calculos.md) | Segregação de cálculos em `domain/metricas/` |
| [auditoria-backend-arquitetura-seguranca.md](./auditoria-backend-arquitetura-seguranca.md) | Auditoria SOLID/REST/auth/DevSecOps e fases R0–R5 |
| [matriz-autorizacao-api.md](./matriz-autorizacao-api.md) | Papéis exigidos na borda HTTP (R1) |
| [migracoes-flyway.md](./migracoes-flyway.md) | Regras Flyway: nomenclatura, CI, cutover Alembic |
| [planejamento-pendencias.md](./planejamento-pendencias.md) | Progresso recente, issues abertas, roteiro de teste e próximos passos |
| [paridade-legado-api-frontend.md](./paridade-legado-api-frontend.md) | Mapa Flask × API × React (paridade e roadmap)                        |
| [especificacao-metricas-plano-acao-comparativo.md](./especificacao-metricas-plano-acao-comparativo.md) | Plano de ação, nota 0–5, comparativo por UUID e roadmap |
| [processo-entrega.md](./processo-entrega.md)                         | Issues, branches, PR, CI, definição de pronto, autoria               |
| [design-system.md](./design-system.md)                               | Tokens, UI corporativa e WCAG 2.2 AA                                 |
| [adr/](./adr/)                                                       | Architecture Decision Records                                        |
| [licoes/](./licoes/)                                                 | Lições deste projeto (erros e decisões para não repetir)             |

Regras globais (todos os projetos): [`claude-config`](https://github.com/Krsoliveira/claude-config). Lições transferíveis entre projetos vão para `~/.claude/ia-memory/` após validação; lições só do SGA ficam em `docs/licoes/`.
