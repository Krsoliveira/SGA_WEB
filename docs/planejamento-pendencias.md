# Planejamento — progresso e pendências (SGA)

Atualizado: **2026-12-20** (pós-`V014`, release **`v1.0.0`**, DT-05 concluída).

Documento vivo para registrar **entregas consolidadas**, **dívidas técnicas encerradas** e **próximos passos opcionais**.

---

## 1. Entregas consolidadas na `main` / `develop`

| Bloco / PR | Resumo |
|------------|--------|
| **#30–#32** | Códigos sequenciais filial/categoria (`V006`), pacote `filial_catalogo_padrao` (`V007`), extras de catálogo no detalhe da auditoria, `GestorRoute` e scripts dev. |
| **V008** | Enriquecimento de filiais (`uf`, `gestor_nome`, `gestor_tratamento`, `centro_custo`, obrigatoriedade de pacote) e colaboradores (`cargo_funcional`, `data_admissao`), além da tela `/perfil/senha` (#8). |
| **V009** | Versionamento do catálogo de atividades, textos-modelo, passo a passo e ficha PDF. |
| **V010** | Execução da auditoria em 8 colunas, equipe participante (`auditoria_colaboradores`), capa e histórico das 2 últimas visitas da unidade. |
| **V011** | Revisão item a item por atividade (`ABERTA → RESPONDIDA → SANADA`), confirmação de leitura e diálogo dedicado. |
| **V012** | Pendências da unidade (com reincidência), recuperações financeiras (`R$`) e KPIs no dashboard. |
| **V013** | Planejamento anual (matriz trimestral `T1–T4`) e cronograma de visitas. |
| **#62–#65** | Otimizações SQL/ASGI/Vite e redesign Dark Obsidian Bento com gráficos interativos e auditoria em abas. |
| **#66–#75 / V014** | Correção de histórico de visitas (somente concluídas), alcance no cronograma, CSP/Cache-Control/HSTS no Nginx e API, rate limit em `/perfil/senha`, deduplicação de catálogo e revogação JWT via `iss`/`aud`/`token_version` (ADR-0009). |
| **v1.0.0 (2026-12-20)** | Licença MIT, README de portfólio com 4 diagramas Mermaid e 6 prints fictícios, remoção de sigla interna dos textos visíveis/PDF, correção da legenda do dashboard, purga do histórico legado (`gerenciador.db`, `database.py`, `background.jpg`), ações fixadas por SHA completo, workflow de release com SBOM CycloneDX e varredura semanal agendada (Grype). |

### Decisões de produto consolidadas

- Código de filial/categoria: **inteiro sequencial** não editável.
- Pacote de atividades: definido na **filial**; na **auditoria** entram apenas extras fora do pacote (com opção de perpetuar).
- UUID do catálogo: estável (`UUID v7`) para comparativo histórico e reincidência entre visitas.
- Numeração do relatório (`YYYY.NNNN`): gravada em UTC na abertura e imutável.
- Relatório em `CONCLUIDO`: imutável (sem exclusão física).

---

## 2. Dívidas técnicas e issues

### Concluídas

- **DT-05 (Issue #60):** documentação [`paridade-legado-api-frontend.md`](./paridade-legado-api-frontend.md) e este arquivo atualizados para o estado real pós-`V014` e `v1.0.0`; `README.md` de portfólio entregue com 4 diagramas Mermaid verificados contra o schema e workflows.
- **Supply chain / SBOM:** `ci.yml`, `release.yml` e `sbom-scan-agendado.yml` com 100% das actions fixadas por SHA completo e assets `*.cdx.json` anexados na release `v1.0.0`.
- **Higiene do histórico:** artefatos legados purgados da árvore e de todas as refs ativas no remoto.

### Pendências residuais / backlog opcional

| Item | Natureza | Ação sugerida |
|------|----------|---------------|
| **Proteção de branch no GitHub** | Governança | Ativar proteção em `main` e `develop` exigindo PR, checks obrigatórios do CI, conversas resolvidas e bloqueio de force push/exclusão. |
| **Cache interno de PRs antigas** | Segurança (pré-abertura) | Caso `gerenciador.db` antigo contivesse dados reais sensíveis, confirmar limpeza junto ao suporte do GitHub ou publicar em novo repositório limpo. |
| **UI dedicada para POPs** | Produto (opcional) | API `/pops/*` já está pronta; o fluxo operacional atual já é atendido pelo catálogo com passo a passo. |
| **Abertura para público** | Decisão manual | Alterar visibilidade de `PRIVATE` para `PUBLIC` após revisar os pontos acima. |

---

## 3. Verificação local (Definição de Pronto)

```powershell
# Backend
.\backend\.venv\Scripts\ruff.exe check backend
.\backend\.venv\Scripts\ruff.exe format --check backend
.\backend\.venv\Scripts\python.exe -m mypy --config-file backend/pyproject.toml
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q

# Frontend
npm --prefix frontend run typecheck
npm --prefix frontend run lint
npm --prefix frontend test -- --run
npm --prefix frontend run build
```

---

## 4. Comandos rápidos (ambiente local)

| Ação | Comando |
|------|---------|
| Infra + migrações + admin | `.\scripts\dev-up.ps1 -SeedAdmin` |
| Só seed admin | `.\scripts\dev-up.ps1 -SeedAdmin -SkipDocker` |
| API em terminal integrado | `.\scripts\dev.ps1 -InPlace -SkipDocker` |
| Front em terminal integrado | `.\scripts\dev.ps1 -InPlace -SkipDocker -Servico front` |
| Dados demo locais | `.\backend\.venv\Scripts\python.exe scripts\seed-demo-cadastros.py` |
| Gerar SBOM local | `.\scripts\generate-sbom.ps1` |
