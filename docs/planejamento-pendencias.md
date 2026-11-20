# Planejamento — progresso e pendências (SGA)

Atualizado: **2026-11-20** (pós-merge **PR #32** na `main`).

Documento vivo para alinhar **o que já entregamos**, **issues em aberto**, **roteiro de teste manual** e **próximas prioridades**.

---

## 1. Entregas recentes (validadas em CI / merge na main)

| PR / tema | Resumo |
|-----------|--------|
| **#30** | Códigos sequenciais filial/categoria (V006), pacote `filial_catalogo_padrao` (V007), data prevista na abertura, atividade ad hoc no detalhe. |
| **#31** | Integração da linha `docs/processo-governanca` → `main` (fases métricas, dashboard, cadastros, Flyway). |
| **#32** | Extras de catálogo **no detalhe** da auditoria (só itens não vinculados à unidade; opcão perpetuar); painel **Atividades padrão**; `GestorRoute` (ADMIN+MANAGER); `dev.ps1 -InPlace` / `dev-up.ps1 -SkipDocker`. |

### Decisões de produto (pós-teste) registradas

- Código de filial/categoria: **inteiro sequencial** (1, 2, 3…), não editável.
- Pacote de atividades: definido na **filial**; na **auditoria** só entram extras **não** vinculados ao pacote (incluir com ou sem perpetuar na unidade).
- UUID do catálogo: mantido; copiar na UI.
- Nova auditoria: sem seleção de catálogo no modal (só metadados + datas).

---

## 2. Issues GitHub — situação

### Fechadas na integração (comportamento na `main`)

Issues **#3, #6, #9, #12, #14** foram fechadas via **PR #31** (`Closes` no corpo). Conferir no GitHub se o estado reflete após merge na branch padrão.

### Ainda abertas (backlog priorizado)

| Issue | Título | Situação real (2026-11-20) |
|-------|--------|----------------------------|
| **#4** | Detalhe: atividades, anexos, fluxo | **Parcial:** atividades, workflow, plano, comparativo, nota, extras catálogo ✅ — **anexos sem UI** ❌ |
| **#5** | PDF e download de anexos | **API ✅** — **botões/UI no detalhe** ❌ |
| **#7** | POPs: listagem e editor | **API + ciclo** ✅ — **telas React** ❌ |
| **#8** | Usuários e troca de senha | **API** ✅ — **telas admin + perfil** ❌ |
| **#2** | Lições / espelho claude-config | Chore documental |

**Sugestão de ordem para próximas issues:**

1. **#4 + #5** (mesmo epic UI): anexos + PDF no `AuditoriaDetalhePage`.
2. **#7** POPs (hub + editor de passos).
3. **#8** usuários / `PATCH /perfil/senha`.

---

## 3. Roteiro de teste manual (ambiente zerado)

Pré-requisitos: [`DEV.md`](./DEV.md) — `docker compose`, Flyway V001–V007, `SGA_ADMIN_SENHA` com **letra + número** (≥ 8 chars).

### Bootstrap

```powershell
docker compose down -v          # só se quiser zerar tudo
.\scripts\dev-up.ps1 -SeedAdmin
# API + front: dev.ps1 -InPlace (aba 1) e -Servico front (aba 2)
```

### Fluxo feliz (cadastro → auditoria)

| # | Passo | Onde | Critério |
|---|--------|------|----------|
| 1 | Login admin | `/login` | 200, dashboard |
| 2 | Confirmar tipo **GERAL** | `/admin/tipos-negocio` | Já existe (Flyway V002); não recriar GERAL |
| 3 | Cadastrar atividades | `/admin/catalogo-atividades` | Tipo GERAL, título + descrição; UUID na lista |
| 4 | Categoria | `/admin/categorias` | Código auto |
| 5 | Filial + pacote | `/admin/filiais` | Tipo GERAL, ≥ 1 atividade marcada |
| 6 | Nova auditoria | Dashboard | Datas; atividades do pacote na abertura |
| 7 | Detalhe | `/auditorias/{id}` | Incluir atividade **fora** do pacote; perpetuar ou só visita |
| 8 | Elaboração | Detalhe | Atividade ad hoc; avaliar; submeter → aprovar → concluir (conforme papel) |

### Casos de erro a exercitar

- Abrir auditoria sem pacote na filial → 422 mensagem clara.
- Incluir mesma atividade de catálogo duas vezes no relatório → 422.
- Submeter com atividade `PENDENTE` → 422; NC só na submissão quando situação exige texto.

---

## 4. Pendências técnicas / dívida conhecida

- Atualizar **`paridade-legado-api-frontend.md`**: resumo executivo ainda diz “~15% frontend” — está desatualizado (dashboard, detalhe, hub admin, métricas).
- **MANAGER** na UI: cadastros liberados; revisar se POPs futuros usam mesmo `GestorRoute`.
- PR **#32** mergeado; clones locais: `git checkout main && git pull`.
- Uploads órfãos após `down -v`: limpar `storage/uploads` se necessário.

---

## 5. Próximo ciclo (proposta)

1. **Especificar** critérios de aceite UI para anexos (#4) e PDF (#5) — uma issue ou duas PRs encadeadas.
2. **Teste manual** usando a seção 3; anotar bugs em nova issue ou `docs/licoes/`.
3. **POPs (#7)** — alinhar com `enterprise-ui` e matriz de autorização.
4. Revisar **#2** (lições já em `docs/licoes/`; espelhar as transferíveis no claude-config quando estabilizar).

---

## 6. Comandos rápidos (Cursor)

| Ação | Comando |
|------|---------|
| Infra + migrações | `.\scripts\dev-up.ps1` |
| Só seed admin | `.\scripts\dev-up.ps1 -SeedAdmin -SkipDocker` |
| API na aba | `.\scripts\dev.ps1 -InPlace -SkipDocker` |
| Front na aba | `.\scripts\dev.ps1 -InPlace -SkipDocker -Servico front` |
| Demo API | `.\backend\.venv\Scripts\python.exe scripts\seed-demo-cadastros.py` |

---

*Revisar este arquivo ao fechar cada epic ou ao planejar sprint.*