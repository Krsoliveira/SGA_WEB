# Auditoria — Backend SGA (arquitetura, SOLID, REST, segurança)

Data: 2026-11-18. Escopo: `backend/app` + testes + CI. Objetivo: comparar o código atual aos critérios de **Clean Architecture**, **SOLID**, **menor privilégio**, **REST**, **injeção de dependências** e **DevSecOps**.

Referências: [ADR-0002](./adr/ADR-0002-maquina-de-estados-e-autorizacao-auditorias.md), [ADR-0003](./adr/ADR-0003-seguranca-autenticacao-erros-e-uploads.md), [ADR-0007](./adr/ADR-0007-clean-architecture-calculos-dominio.md), [arquitetura-dominio-e-calculos.md](./arquitetura-dominio-e-calculos.md).

---

## 1. Veredito executivo

| Área | Situação | Comentário |
|------|-----------|------------|
| Camadas (router → service → repo) | **Bom** | Regra geral respeitada; routers finos na maior parte. |
| Domínio puro | **Bom** | `domain/policies.py`, `pop_policies.py`; métricas ainda não implementadas. |
| Autenticação JWT | **Bom** | Bearer, Argon2id, timing constante no login, mensagem única. |
| Autorização + anti-IDOR | **Bom** | Alcance por objeto em auditorias; testes dedicados. |
| Menor privilégio (RBAC) | **Bom com ressalvas** | Papéis em **services**; falta dependências declarativas em rotas sensíveis. |
| REST | **Bom (híbrido intencional)** | Recursos + ações de workflow (`/submeter`); aceito pelo ADR-0002. |
| Injeção de dependências | **Parcial** | FastAPI `Depends` para DB/settings/usuário; **sem ports** para repositórios. |
| Polimorfismo / abstração | **Baixo (proposital)** | Funções e módulos; poucas classes estratégia — adequado a um monólito pequeno. |
| DevSecOps | **Bom** | Ruff (incl. Bandit), mypy strict, pip-audit, testes IDOR, cobertura 90%. |

**Conclusão:** o backend **já vai na direção** do que você descreveu em segurança e separação de camadas. Refatorar “tudo” para **máximo** polimorfismo **não** é recomendado (custo > benefício). O alvo é **reforçar** pontos fracos (autorização declarativa, contratos de teste, domínio de métricas, Flyway) sem interfaces artificiais em todo repositório.

---

## 2. Clean Architecture — mapa atual

```text
HTTP  → api/v1/*     → schemas (DTO StrictInput / OrmOutput)
       → services/*  → ordem: carregar → domain → mutar → repo → trilha
       → domain/*    → políticas e (futuro) metricas/
       → repositories/* → SQLAlchemy parametrizado
       → models/*    → ORM
```

**Conformes**

- Transições de auditoria em endpoints dedicados, não `PATCH` com `status` (ADR-0002).
- Erros RFC 9457; sem stack em resposta.
- Upload com validação de tamanho, magic bytes, download autorizado.

**Desvios / dívida**

| Sev. | Local | Problema | Direção |
|------|-------|----------|---------|
| Médio | Vários `services/*` | Funções livres importam repos concretos | Aceitável no monólito; ports só se houver 2ª implementação ou pacote `domain` precisar isolar I/O |
| Médio | `repositories/auditorias_repo.py` | Parte do filtro de alcance no SQL | Mantém defesa em profundidade; garantir que **services** sempre chamem políticas antes de mutar |
| Baixo | Alguns routers | Montagem de DTO/lista no router | Mover para funções de mapeamento em `schemas/` se crescer |

---

## 3. SOLID (honesto)

| P | Avaliação |
|---|-----------|
| **S** | Services por domínio (auth, cadastros, auditorias, pops) — ok. `auditorias_service.py` grande: candidato a fatiar por transição/agregado na refatoração fase 2. |
| **O** | Novos comportamentos via novos endpoints/casos de uso, não herança — ok para API. Métricas: estender `domain/metricas/` em vez de `if` em service. |
| **L** | Pouca herança; N/A na prática. |
| **I** | Sem interfaces de repositório — **não** criar `IAuditoriaRepo` sem segundo adapter. |
| **D** | Services dependem de repos concretos; **inversão real** hoje = `Depends(get_db)` + `create_app(settings)` em testes. |

---

## 4. Menor privilégio e autorização

**O que já funciona**

- `AUDITOR`: escopo em auditorias próprias; POPs próprios em rascunho.
- `MANAGER`: equipe + segregação na aprovação de relatório.
- `ADMIN`: global com trilha em overrides.
- Cadastros mutáveis: `_exigir_gestor_organizacional` em writes.
- Usuários: operações sensíveis só `ADMIN`.

**Melhorias recomendadas (fase 1 de refatoração)**

1. `app/api/authorization.py`: fábricas `RequireRole(Role.ADMIN)`, `RequireManagerOrAdmin`, composição com `CurrentUserDep`.
2. Aplicar em rotas de **escrita** admin (hoje confiança só no service — defesa dupla).
3. Documentar matriz **rota × papel × escopo** em `docs/matriz-autorizacao-api.md` (gerada manualmente, revisada a cada endpoint novo).

**Não é falha:** leitura de filiais/categorias por qualquer autenticado (necessário para selects do dashboard).

---

## 5. API RESTful

**Alinhado**

- Prefixo `/api/v1`, substantivos, paginação (`page`, `size`), `201` em criação, `ProblemDetails` em erro.
- Métodos: `GET` leitura, `POST` criação e **comandos** de workflow, `PATCH` atualização parcial segura.

**Híbrido (aceito)**

- `POST …/submeter|aprovar|rejeitar|concluir` — máquina de estados explícita (melhor que PUT genérico).

**Melhorias opcionais (baixa prioridade)**

- Separar routers `/filiais` e `/categorias` (hoje mesmo arquivo — ok).
- Cabeçalhos `ETag` / condicional em relatório `CONCLUIDO` — pós-MVP.

---

## 6. Injeção e inversão de dependências

**Hoje**

- `create_app(settings=None)` — testável.
- `get_db`, `get_settings`, `get_current_user` — injeção via FastAPI.
- Testes: `TestClient` + Postgres real (integração forte).

**Alvo proporcional (não “framework próprio”)**

| Mecanismo | Quando usar |
|-----------|-------------|
| `Depends` + deps de papel | Toda rota privilegiada |
| `Settings` injetável | Já feito |
| **Protocol** de porta | Storage de anexos, relógio, emissor JWT **se** surgir segundo adapter ou teste unitário sem DB |
| Container IoC global | **Não** adotar (FastAPI já resolve) |

---

## 7. DevSecOps efetivo

| Controle | Estado |
|----------|--------|
| pip-audit no CI | Sim |
| Ruff + regras segurança | Sim |
| mypy strict | Sim |
| Testes anti-IDOR / 403 | Sim (auditorias, POPs, anexos, usuários) |
| Rate limit login | Sim (IP direto, não X-Forwarded-For) |
| Segredos fora do git | Sim (+ job CI) |
| Mass assignment | `StrictInputSchema` |

**Gaps**

| Sev. | Item | Ação |
|------|------|------|
| Médio | Sem SAST/DAST externo | Opcional: CodeQL no GitHub quando repo estabilizar |
| Baixo | Rate limit só em login | Avaliar limite em `/auth` e uploads se houver abuso |
| Baixo | Pre-commit local | Documentar em DEV.md (ruff + pytest subset) |

---

## 8. Programa de refatoração (ordem)

Não executar tudo de uma vez. Cada fase = issue + PR + CI verde.

| Fase | Entrega | Fecha dívida |
|------|---------|--------------|
| **R0** | Merge remoção Flask (#15), #14 Flyway baseline | Solo legado / migração |
| **R1** | `authorization.py` + matriz rota×papel + testes 403 em rotas admin | Menor privilégio declarativo |
| **R2** | Fatia `auditorias_service` (submeter/aprovar/concluir/atividades) sem mudar contrato API | SRP |
| **R3** | `domain/metricas/*` conforme ADR-0007 + testes puros | Cálculos segregados |
| **R4** | #12 identidade (Flyway `V002`) | Schema novo |
| **R5** | Opcional: `Protocol` FileStorage se extrair storage | D/IP só com ganho medido |

**Explicitamente fora do escopo:** interfaces para cada repositório, camada “application service” Java-style, polimorfismo em todos os enums.

---

## 9. Definition of Done (refatoração)

- Comportamento coberto por teste existente ou novo.
- Nenhuma regra nova em router/repo.
- `ruff`, `mypy`, `pytest`, cobertura ≥ meta atual.
- ADR ou este doc atualizado se mudar contrato ou padrão de auth.