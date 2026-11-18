# Mapa de paridade — referência histórica Flask × API `/api/v1` × React

Referência para planejar issues do frontend. O **código Flask da raiz foi removido**; este documento mantém o inventário funcional da migração.  
**Legenda:** ✅ pronto · ⚠️ parcial ou comportamento diferente · ❌ ausente · — não aplicável.

## Resumo executivo

| Camada | Situação |
|--------|----------|
| **API FastAPI** | Núcleo operacional **implementado** (auth, cadastros, POPs, auditorias completas, anexos, PDF, dashboard). Alguns comportamentos do Flask **não são replicados** de propósito (exclusão física de relatório/categoria). |
| **Frontend React** | **Fundação:** login + dashboard (KPIs + tabela). **~15%** da paridade de telas Flask. |
| **Flask legado** | **Removido do repositório** (issue #9). Tabela abaixo = histórico para paridade de telas. |

```text
Flask (telas)          API v1                 Frontend (hoje)
─────────────          ──────                 ───────────────
login          ──────► POST /auth/login      ✅ LoginPage
dashboard      ──────► GET /dashboard/resumo   ✅ KPIs
               ──────► GET /auditorias        ✅ tabela
relatorio/*    ──────► GET/PATCH + fluxo       ❌
admin/*        ──────► /usuarios, cadastros,   ❌
                       /pops
```

## 1. Autenticação e sessão

| Funcionalidade (Flask) | API | Frontend |
|------------------------|-----|----------|
| Login formulário | ✅ `POST /auth/login` | ✅ |
| Logout | — (JWT: descartar token) | ⚠️ botão sai; sem endpoint |
| Sessão servidor | — (stateless JWT) | ✅ `sessionStorage` |
| Alterar própria senha | ✅ `PATCH /perfil/senha` | ❌ |
| Editar próprio perfil (nome, etc.) | ⚠️ só admin via `PATCH /usuarios/{id}` | ❌ |
| Rate limit login | ✅ por IP | — (transparente) |

## 2. Dashboard e listagem de auditorias

| Funcionalidade (Flask) | API | Frontend |
|------------------------|-----|----------|
| KPIs por status | ✅ `GET /dashboard/resumo` | ✅ cards clicáveis |
| Lista de relatórios | ✅ `GET /auditorias` (paginação, filtros) | ⚠️ lista sem filtros de filial/categoria/busca |
| **Novo relatório** (modal categoria + filial) | ✅ `POST /auditorias` | ❌ |
| Abrir detalhe do relatório | ✅ `GET /auditorias/{id}` | ❌ (sem link na tabela) |
| Excluir relatório (Admin/Manager) | ❌ **sem** `DELETE` auditoria (regra ADR: rastreabilidade) | ❌ |
| Atalho “Gerir Manuais” (POPs) | ✅ API `/pops` | ❌ |

## 3. Relatório (detalhe, workflow, atividades)

| Funcionalidade (Flask) | API | Frontend |
|------------------------|-----|----------|
| Tela do relatório + atividades | ✅ detalhe com `atividades[]` | ❌ |
| Editar datas/meta do relatório | ✅ `PATCH /auditorias/{id}` (sem `status`) | ❌ |
| Adicionar atividade manual | ✅ `POST .../atividades` | ❌ |
| Editar atividade (situação, NC, recomendação) | ✅ `PATCH .../atividades/{id}` | ❌ |
| Remover atividade | ✅ `DELETE .../atividades/{id}` | ❌ |
| Submeter / aprovar / rejeitar / concluir | ✅ endpoints dedicados | ❌ |
| Override ADMIN na aprovação | ✅ corpo `justificativa_override` | ❌ |
| Conclusão forçada ADMIN | ✅ `forcar_conclusao` + justificativa | ❌ |
| Gerar PDF | ✅ `GET .../pdf` | ❌ |
| Anexar evidência | ✅ `POST` multipart | ❌ |
| Download anexo | ✅ download autenticado | ❌ |
| Remover anexo | ✅ `DELETE` | ❌ |

## 4. Administração — usuários

| Funcionalidade (Flask) | API | Frontend |
|------------------------|-----|----------|
| Listar usuários | ✅ `GET /usuarios` (paginado) | ❌ |
| Criar usuário | ✅ `POST /usuarios` (ADMIN) | ❌ |
| Editar usuário / papel / gerente | ✅ `PATCH /usuarios/{id}` | ❌ |
| Resolver nome por código (`/api/get-user-name/...`) | ❌ **não** exposto na v1 | ❌ |
| Auditor edita a si (Flask) | ⚠️ via mesmo PATCH com regras de papel | ❌ |

## 5. Administração — filiais e categorias

| Funcionalidade (Flask) | API | Frontend |
|------------------------|-----|----------|
| Listar / criar filial | ✅ | ❌ |
| Editar filial | ✅ `PATCH /filiais/{id}` (`ativa`, nome, cidade) | ❌ |
| **Deletar** filial | ❌ Flask deleta; API **desativa** (`ativa=false`) | ❌ |
| Listar / criar categoria | ✅ | ❌ |
| Editar categoria | ✅ `PATCH /categorias/{id}` | ❌ |
| **Deletar** categoria | ❌ Flask deleta; API **desativa** | ❌ |

## 6. POPs (manuais)

| Funcionalidade (Flask) | API | Frontend |
|------------------------|-----|----------|
| Listagem POPs | ✅ `GET /pops` | ❌ |
| Criar POP | ✅ `POST /pops` | ❌ |
| Editor de passos (AJAX) | ✅ `PUT /pops/{id}/passos` | ❌ |
| Submeter / publicar / devolver | ✅ POST dedicados | ❌ |
| Arquivar / excluir (regras histórico) | ✅ `arquivar`, `DELETE` com política | ❌ |
| Detalhe POP | ✅ `GET /pops/{id}` | ❌ |

## 7. Diferenças intencionais (não são “falta de API”)

| Tema | Legado Flask | Stack nova |
|------|--------------|------------|
| Exclusão de relatório | DELETE físico (Admin/Manager) | **Sem** exclusão; auditoria imutável em `CONCLUIDO` |
| Exclusão filial/categoria | DELETE | Inativação (`ativa`) |
| Autenticação | Sessão cookie + werkzeug | JWT Argon2 + RFC 9457 |
| Uploads | Pasta `uploads/` pública por URL | UUID + download autorizado |
| HTML em POPs | Mistura em templates | Texto puro estruturado (blocos) |
| Banco | SQL Server | PostgreSQL 17 |

## 8. Roadmap sugerido (frontend + issues)

Ordem recomendada para aproximar paridade **sem** reabrir o Flask:

1. **Dashboard completo** — [#3](https://github.com/Krsoliveira/sga-web-flask/issues/3)
2. **Detalhe da auditoria** — [#4](https://github.com/Krsoliveira/sga-web-flask/issues/4)
3. **PDF e anexos** — [#5](https://github.com/Krsoliveira/sga-web-flask/issues/5)
4. **Cadastros** — [#6](https://github.com/Krsoliveira/sga-web-flask/issues/6)
5. **POPs** — [#7](https://github.com/Krsoliveira/sga-web-flask/issues/7)
6. **Usuários e perfil** — [#8](https://github.com/Krsoliveira/sga-web-flask/issues/8)
7. ~~**Remover legado Flask**~~ — [#9](https://github.com/Krsoliveira/sga-web-flask/issues/9) **concluído**

Outras issues: [#2](https://github.com/Krsoliveira/sga-web-flask/issues/2) (lições → ia-memory no fim do projeto).

Cada bloco deve virar **issue GitHub** com critérios de aceite e `Closes #N` no PR (ver `docs/processo-entrega.md`).

## 9. Onde validar a API hoje

- OpenAPI: `GET /api/v1/docs` (com `ENVIRONMENT=development`).
- Testes de comportamento: `pytest backend/tests` (fluxo, anexos, PDF, POPs, auth).

---

*Última revisão alinhada ao backend na branch `docs/processo-governanca` e frontend fundação (login + dashboard).*