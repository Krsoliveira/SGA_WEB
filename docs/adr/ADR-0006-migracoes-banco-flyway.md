# ADR-0006: Migrações de banco com Flyway (SQL versionado)

- **Status:** Aceito — cutover concluído (issue #14, 2026-11-18)
- **Data:** 2026-11-18
- **Guia operacional:** [`../migracoes-flyway.md`](../migracoes-flyway.md)
- **Relacionado:** ADR-0001 (substitui apenas a escolha **Alembic**; mantém PostgreSQL 17 + SQLAlchemy 2 nos modelos)

## Contexto

O SGA hoje versiona schema com **Alembic** (`backend/alembic/`). Para o portfólio e para fases com várias migrações (Fase 2 em diante: tipos de negócio, UUID, métricas), o time adotará o **modelo Flyway**: scripts SQL imutáveis, ordem determinística e histórico em `flyway_schema_history`.

SQLAlchemy continua mapeando entidades em runtime; a **fonte de verdade do schema aplicado no PostgreSQL** passa a ser o diretório SQL do Flyway.

## Alternativas consideradas

1. **Manter Alembic:** autogenerate Python-friendly, já integrado ao CI; porém diverge da decisão de padronizar Flyway e mistura duas ferramentas se Flyway for introduzido em paralelo sem regra clara.
2. **Flyway Community (SQL em `backend/flyway/sql/`):** alinhado à indústria, revisão de DDL explícita em PR, mesmo fluxo em dev/CI/produção via CLI ou imagem Docker.
3. **Apenas convenção “estilo Flyway” com Alembic:** não atende ao pedido de usar o método Flyway de fato.

## Decisão

Adotar a **Alternativa 2**, conforme [`migracoes-flyway.md`](../migracoes-flyway.md):

1. Migrações **somente** em `backend/flyway/sql/` (versionadas `V…__….sql`; repeatable `R__….sql` quando necessário).
2. **Proibido** alterar migração já aplicada em qualquer ambiente; correção = nova versão `V…`.
3. **Alembic descontinuado** após migração de baseline:
   - `V001__schema_inicial_sga.sql` espelha o schema atual (equivalente ao revision inicial Alembic).
   - Remover passo Alembic do CI e de `scripts/dev-up.ps1` em PR dedicado de **cutover** (não neste ADR sozinho).
4. Aplicação de migrações **fora** do `lifespan` da API (script, Compose ou job CI), como já era exigido para Alembic.
5. **Community Edition:** sem `undo` automático; rollback operacional via script manual documentado na issue ou migração corretiva forward.

## Consequências

- **Positivas:** narrativa clara no portfólio; DDL revisável; histórico único no banco; encaixa com entregas fatiadas (cada issue = um ou mais `V…`).
- **Negativas / Cuidados:** PR de cutover (Alembic → Flyway) é sensível; exige teste CI em banco vazio e baseline; modelos SQLAlchemy devem ser atualizados na mesma PR que o `V…`; sem autogenerate — disciplina humana + testes.
- **Bloqueio:** entregas de schema (ex.: issue #12) devem **aguardar** aceite deste ADR e, preferencialmente, conclusão do PR de baseline/cutover, salvo decisão explícita de incluir `V002` já no mesmo PR de cutover.

## Próximo passo

1. Dono do produto: **Aceitar** ADR-0006.
2. PR **chore/flyway-baseline**: `V001`, Flyway no CI/dev, remoção Alembic.
3. PR **feat/12-…** com `V002__tipo_negocio_e_catalogo.sql` (ou superior).