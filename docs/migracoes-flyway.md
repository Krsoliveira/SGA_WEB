# Migrações de banco — Flyway (SGA)

Norma operacional para PostgreSQL 17 do SGA. Decisão de arquitetura: [ADR-0006](./adr/ADR-0006-migracoes-banco-flyway.md).

## 1. Princípios

| Regra | Detalhe |
|-------|---------|
| **SQL versionado** | Toda mudança de schema (DDL) ou dado de referência obrigatório vai em arquivo Flyway. |
| **Imutabilidade** | Arquivo `V…` já aplicado **nunca** é editado. Ajuste = novo `V…`. |
| **Um assunto por migração** | Preferir migrações pequenas e reversíveis conceitualmente (forward-fix). |
| **Fora da API** | `flyway migrate` roda em script local, job CI ou container — **não** no `lifespan` do FastAPI. |
| **Modelos alinhados** | Na mesma PR: `V…sql` + entidades SQLAlchemy + testes que exercitam o schema. |

## 2. Layout no repositório

```text
backend/
├── flyway/
│   ├── flyway.conf          # padrões locais (URL via env)
│   └── sql/
│       ├── V001__schema_inicial_sga.sql
│       ├── V002__exemplo.sql
│       └── R__views_relatorio.sql   # só se necessário (repeatable)
├── app/models/              # SQLAlchemy (runtime)
└── alembic/                 # legado até PR de cutover (depois removido)
```

## 3. Nomenclatura de arquivos

### 3.1 Versioned (obrigatório para DDL)

- Padrão: `V{versão}__{descricao_snake}.sql`
- Versão: **numérica sequencial com padding** — `V001`, `V002`, … `V010` (evita ordenação lexicográfica errada).
- Descrição: snake_case, ASCII, sem espaços — ex.: `V003__tipo_negocio_e_filial.sql`.
- **Um arquivo = uma entrega lógica** (pode linkar à issue: corpo da PR cita `V003`).

### 3.2 Repeatable (opcional)

- Padrão: `R__{descricao}.sql`
- Uso: views, grants, funções que podem ser recriadas (`CREATE OR REPLACE`).
- Rodam após as versioned, quando o checksum mudar.

### 3.3 O que não usar no Community

- `U…` (undo) — só Flyway Teams; neste projeto rollback = novo `V…` corretivo ou runbook manual.

## 4. Conteúdo das migrações SQL

- Encoding **UTF-8**, fim de linha **LF** (`.editorconfig`).
- Cabeçalho breve em comentário: propósito, issue, autor/data.
- PostgreSQL idiomático: `TIMESTAMPTZ`, `JSONB`, constraints nomeadas (`fk_`, `uq_`, `ck_`).
- **Transação:** DDL que o PostgreSQL permite em transaction block; operações destrutivas (`DROP`, `ALTER` pesado) em migração dedicada com nota de risco na PR.
- **Dados de referência** (seed mínimo, tipo “Geral” default): podem ir no mesmo `V…` se forem idempotentes ou em `V…` só de seed após tabelas existirem — evitar seed pesado; admin CLI continua para usuário inicial.
- **Nunca** segredo, PII ou senha em SQL versionado.

Exemplo de cabeçalho:

```sql
-- V003__tipo_negocio_e_filial.sql
-- Issue #12: tipos de negócio, FK em filiais, catálogo com UUID.
```

## 5. Histórico e ambientes

- Flyway registra em `flyway_schema_history` (schema padrão `public`, configurável se necessário).
- Mesma ordem de `V…` em **dev**, **CI** e **produção**; não há “migration só em dev”.
- **Baseline:** primeiro deploy Flyway em banco que já tinha Alembic exige PR de cutover documentado (ver §8).

## 6. Configuração e execução

### 6.1 Variáveis

Usar `DATABASE_URL` do projeto convertida para JDBC no Flyway, ou variáveis explícitas:

- `FLYWAY_URL` — ex.: `jdbc:postgresql://127.0.0.1:5433/sga`
- `FLYWAY_USER` / `FLYWAY_PASSWORD` — alinhados ao `docker-compose.yml`

`flyway.conf` mínimo (valores sensíveis via env):

```properties
flyway.locations=filesystem:sql
flyway.validateMigrationNaming=true
flyway.baselineOnMigrate=false
```

### 6.2 Desenvolvimento local (alvo após cutover)

Substituir `alembic upgrade head` por Flyway, por exemplo:

```powershell
docker run --rm `
  -v "${PWD}/backend/flyway/sql:/flyway/sql" `
  -v "${PWD}/backend/flyway/flyway.conf:/flyway/conf/flyway.conf" `
  --network host `
  flyway/flyway:10-alpine migrate
```

Ou CLI Flyway instalado localmente apontando para `backend/flyway/`.

`scripts/dev-up.ps1` e [`DEV.md`](./DEV.md) serão atualizados no PR de cutover.

### 6.3 CI

Substituir o job “ciclo Alembic” por:

1. Subir PostgreSQL 17 (como hoje).
2. `flyway migrate` em banco vazio (aplica `V001`…`head`).
3. `pytest backend/tests`.

Opcional (recomendado após estabilizar): segundo job ou step que parte de dump `V001` e aplica só `V00N` da branch.

## 7. Fluxo de trabalho (issue → PR)

1. Issue descreve mudança de schema.
2. Branch `feat|fix|chore/…` a partir da base atualizada.
3. Adicionar **próximo** `V00N__….sql` (sem pular número).
4. Atualizar modelos, repositórios, testes.
5. PR: checklist
   - [ ] Novo `V…` incluído
   - [ ] Nenhum `V…` antigo alterado
   - [ ] CI verde com Flyway
   - [ ] Rollout/rollback descritos (forward-fix ou runbook)
6. Após merge: demais devs rodam `dev-up` / `flyway migrate`.

## 8. Cutover Alembic → Flyway (uma vez)

1. Gerar `V001__schema_inicial_sga.sql` equivalente ao `upgrade head` atual do Alembic (dump estrutural ou hand-crafted revisado).
2. Ambiente **novo**: apenas Flyway.
3. Ambiente **existente** de desenvolvimento:
   - Se schema já está no head Alembic: `flyway baseline -baselineVersion=1` **ou** migrate com `baselineOnMigrate` conforme runbook do PR (decisão documentada no PR de cutover).
4. Remover `backend/alembic/`, `alembic.ini`, dependência `alembic` se não houver outro uso.
5. Atualizar ADR-0001 com nota “migrações: ver ADR-0006”.

## 9. Relação com SQLAlchemy

- Modelos em `app/models/entities.py` (e futuros módulos) refletem o schema **após** `V…`.
- Não há autogenerate: diff é revisão humana na PR.
- Testes de integração garantem que API e constraints batem com o SQL.

## 10. Erros comuns (proibidos)

- Renomear ou reordenar `V…` já mergeados.
- Colar `ALTER` de issues diferentes no mesmo `V…` sem relação.
- Rodar SQL manual em produção sem `V…` correspondente no repositório.
- Duas ferramentas ativas (Alembic + Flyway) após cutover.

## 11. Definição de pronto (migração)

- Arquivo `V…` no repositório.
- Flyway migrate OK em banco limpo no CI.
- `pytest backend/tests` verde.
- Documentação de rollout na PR quando houver impacto em dados existentes.