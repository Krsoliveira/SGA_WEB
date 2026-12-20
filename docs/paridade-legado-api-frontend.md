# Mapa de paridade — referência histórica Flask × API `/api/v1` × React

Inventário funcional da migração concluída do sistema legado Flask para a stack FastAPI + PostgreSQL 17 + React 19 (pós-`V014` e release `v1.0.0`). O **código Flask legado foi removido do repositório**.  
**Legenda:** ✅ pronto · ⚠️ comportamento intencionalmente diferente ou parcial · ❌ ausente · — não aplicável.

## Resumo executivo

| Camada | Situação |
|--------|----------|
| **API FastAPI (`/api/v1`)** | **Concluída** para o fluxo operacional, revisões item a item, pendências, recuperações financeiras, planejamento anual, cronograma, anexos, PDF executivo, catálogo versionado e POPs. |
| **Frontend React 19** | **Operacional completo** para login, perfil/senha, dashboard Bento, listagem filtrável/paginada, detalhe em 5 abas com revisão item a item e evidências, pendências/recuperações, planejamento/cronograma e todos os cadastros administrativos. Resta apenas UI dedicada para POPs (backlog opcional). |
| **Flask legado** | **Removido** da árvore e purgado do histórico (`gerenciador.db`, `database.py`, `static/images/background.jpg`). |

```text
Fluxo                   API v1                                    Frontend (React 19)
─────────────           ──────                                    ───────────────────
login / senha     ────► POST /auth/login · PATCH /perfil/senha    ✅ LoginPage · PerfilSenhaPage
dashboard         ────► GET /dashboard/resumo · GET /auditorias   ✅ DashboardPage (Bento + gráfico)
auditoria/*       ────► GET/PATCH + submeter/aprovar/rejeitar/    ✅ AuditoriaDetalhePage (5 abas)
                        concluir · atividades · anexos · pdf
revisão item      ────► .../atividades/{id}/anotacoes/*           ✅ AnotacoesRevisaoDialog
pendências/recup. ────► /pendencias · /recuperacoes               ✅ PendenciasRecuperacoesPage
planejamento      ────► /planejamento-anual · /cronograma         ✅ PlanejamentoCronogramaPage
cadastros admin/* ────► /usuarios · /filiais · /categorias ·      ✅ /admin/* (5 telas completas)
                        /tipos-negocio · /catalogo-atividades-padrao
pops              ────► /pops/* (ciclo completo + passos)         ❌ UI dedicada (backlog opcional)
```

## 1. Autenticação, sessão e perfil

| Funcionalidade | API | Frontend |
|----------------|-----|----------|
| Login | ✅ `POST /auth/login` | ✅ `LoginPage` |
| Logout | — (JWT stateless; revogação via `token_version`) | ✅ botão sair descarta token |
| Sessão | ✅ JWT Bearer com `iss`/`aud`/`tv` (ADR-0009) | ✅ `sessionStorage` |
| Alterar própria senha | ✅ `PATCH /perfil/senha` (rate limit + revoga tokens) | ✅ `PerfilSenhaPage` |
| Editar próprio perfil (nome, etc.) | ⚠️ apenas `ADMIN` via `PATCH /usuarios/{id}` | ✅ `UsuariosPage` |
| Rate limit login e troca de senha | ✅ por IP remoto confiável (`429` + `Retry-After`) | — (transparente) |

## 2. Dashboard e listagem de auditorias

| Funcionalidade | API | Frontend |
|----------------|-----|----------|
| KPIs por status e gestão | ✅ `GET /dashboard/resumo` (totais, pendências, recuperado) | ✅ cards clicáveis + gráfico SVG |
| Lista paginada e filtrável | ✅ `GET /auditorias` (`status`, `filial_id`, `categoria_id`, `busca`) | ✅ filtros, debounce e paginação |
| Nova auditoria | ✅ `POST /auditorias` (numeração `YYYY.NNNN` persistida) | ✅ `NovaAuditoriaDialog` |
| Abrir detalhe do relatório | ✅ `GET /auditorias/{id}` | ✅ link na tabela |
| Excluir relatório | ⚠️ **sem** `DELETE` (regra ADR-0002: rastreabilidade) | — |

## 3. Relatório (detalhe, workflow, revisão, evidências e PDF)

| Funcionalidade | API | Frontend |
|----------------|-----|----------|
| Tela do relatório em abas | ✅ `AuditoriaDetalheOutput` completo | ✅ 5 abas em `AuditoriaDetalhePage` |
| Capa, equipe participante e textos | ✅ `PATCH /auditorias/{id}` (sem `status`) | ✅ `CapaEquipeSection` |
| Execução em 8 colunas + extras catálogo | ✅ `POST/PATCH/DELETE .../atividades` | ✅ `AtividadesAuditoriaSection` |
| Histórico das últimas visitas (mesma unidade) | ✅ `GET .../historico-visitas` | ✅ `HistoricoVisitasDialog` |
| Revisão item a item (anotações) | ✅ `.../anotacoes` (`ABERTA → RESPONDIDA → SANADA`) | ✅ `AnotacoesRevisaoDialog` |
| Submeter / aprovar / rejeitar / concluir | ✅ endpoints dedicados + segregação | ✅ `WorkflowAuditoriaSection` |
| Override `ADMIN` / conclusão forçada | ✅ justificativa obrigatória auditada | ✅ suportado no workflow |
| Nota `0–5`, plano de ação e comparativo | ✅ cálculo puro no domínio (ADR-0007) | ✅ `PlanoAcaoSection` · `ComparativoVisitaSection` |
| Upload, download e remoção de evidências | ✅ stream 10 MB, assinatura mágica, UUID | ✅ `AnexosAuditoriaSection` |
| Relatório executivo em PDF | ✅ `GET .../pdf` (paisagem, escape XML) | ✅ botão de download autenticado |

## 4. Gestão operacional (pós-V012 / V013)

| Funcionalidade | API | Frontend |
|----------------|-----|----------|
| Pendências da unidade e reincidência | ✅ `GET/POST/PATCH /pendencias` | ✅ `PendenciasRecuperacoesPage` |
| Recuperações financeiras (R$) | ✅ `GET/POST/DELETE /recuperacoes` | ✅ aba na mesma página + KPI no dashboard |
| Planejamento anual (matriz T1–T4) | ✅ `GET/PUT /planejamento-anual` | ✅ `PlanejamentoCronogramaPage` |
| Cronograma de visitas | ✅ `GET/POST/PATCH/DELETE /cronograma` | ✅ aba `Cronograma de Visitas` |

## 5. Administração — usuários, cadastros e catálogo

| Funcionalidade | API | Frontend |
|----------------|-----|----------|
| Colaboradores (CRUD lógico + papel/gestor/redefinição senha) | ✅ `GET/POST/PATCH/DELETE /usuarios` | ✅ `UsuariosPage` |
| Unidades/filiais + pacote padrão + dados de capa | ✅ `GET/POST/PATCH/DELETE /filiais` | ✅ `FiliaisPage` |
| Categorias | ✅ `GET/POST/PATCH/DELETE /categorias` | ✅ `CategoriasPage` |
| Tipos de negócio | ✅ `GET/POST/PATCH/DELETE /tipos-negocio` | ✅ `TiposNegocioPage` |
| Catálogo de atividades (UUID, peso histórico, versões, passo a passo, PDF ficha) | ✅ `/catalogo-atividades-padrao/*` | ✅ `CatalogoAtividadesPage` |

## 6. POPs (manuais)

| Funcionalidade | API | Frontend |
|----------------|-----|----------|
| Listagem, criação e detalhe | ✅ `GET/POST /pops`, `GET /pops/{id}` | ❌ backlog opcional |
| Editor de passos estruturados (texto puro) | ✅ `PUT /pops/{id}/passos` | ❌ backlog opcional |
| Submeter / publicar / devolver / arquivar | ✅ endpoints dedicados | ❌ backlog opcional |

## 7. Diferenças intencionais em relação ao legado Flask

| Tema | Legado Flask | Stack atual |
|------|--------------|-------------|
| Exclusão de relatório | `DELETE` físico | **Sem** exclusão; relatório imutável em `CONCLUIDO` |
| Exclusão filial/categoria/usuário/catálogo | `DELETE` físico | Inativação lógica (`ativa`/`ativo = false`) |
| Autenticação | Sessão cookie + werkzeug | Argon2id + JWT (`iss`/`aud`/`tv`) + RFC 9457 |
| Uploads | Pasta pública por URL | UUID fora da raiz pública + download autorizado |
| HTML em POPs | `\| safe` em templates | Texto puro estruturado (`TEXTO`, `ALERTA`, `TITULO_SECAO`) |
| Banco e migrações | SQL Server / SQLite solto | PostgreSQL 17 + Flyway (`V001`–`V014`) |

## 8. Referências

- Repositório: [`Krsoliveira/SGA_WEB`](https://github.com/Krsoliveira/SGA_WEB)
- Planejamento e status atual: [`planejamento-pendencias.md`](./planejamento-pendencias.md)
- OpenAPI em desenvolvimento: `GET /api/v1/docs` (`ENVIRONMENT=development`)
- Suíte de verificação: `pytest backend/tests` e `npm --prefix frontend test -- --run`

---

*Atualizado em 2026-12-20 (pós-`V014`, release `v1.0.0`, fechamento da dívida técnica DT-05).*
