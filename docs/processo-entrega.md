# Processo de entrega — Issues, branches, PR e CI

## Hierarquia

1. `~/.claude/CLAUDE.md` ([claude-config](https://github.com/Krsoliveira/claude-config))
2. `AGENTS.md` na raiz do clone (quando existir)
3. Este guia e ADRs

## Autoria

Somente o titular do repositório em commits, branches e PRs. Proibido `Co-authored-by` de IA ou menções a ferramentas no histórico público.

## Fluxo

1. Abrir **issue** (templates em `.github/ISSUE_TEMPLATE/`)
2. Branch: `feat|fix|docs|chore/<resumo>`
3. PR com template e `Closes #NN`
4. CI verde (`.github/workflows/ci.yml`)
5. Bug não óbvio → `docs/licoes/` + teste

## Alto risco

Parar e alinhar antes de codar: contrato `/api/v1`, migração com dados, auth/LGPD, infra multi-camada.

## Definição de pronto

Comandos em [`DEV.md`](./DEV.md).

## Lições

Modelo em [`licoes/_modelo.md`](./licoes/_modelo.md). Índice em [`licoes/INDICE.md`](./licoes/INDICE.md).