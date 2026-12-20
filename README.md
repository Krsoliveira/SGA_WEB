# SGA — Sistema de Gestão de Auditorias

[![CI](https://github.com/Krsoliveira/SGA_WEB/actions/workflows/ci.yml/badge.svg)](https://github.com/Krsoliveira/SGA_WEB/actions/workflows/ci.yml)
[![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-blue.svg)](./LICENSE)

Plataforma corporativa para gestão ponta a ponta de **auditorias operacionais e Controles Internos**: catálogo de programas de trabalho com passo a passo, execução padronizada com evidências, revisão técnica item a item, fluxo hierárquico de aprovação, acompanhamento de pendências e recuperações financeiras, planejamento anual e emissão de relatório executivo em PDF.

## O problema de negócio

Em muitas operações com múltiplas unidades, auditorias operacionais ainda dependem de **planilhas soltas, e-mails e pastas compartilhadas**. Esse modelo gera riscos recorrentes para Controle Interno e Auditoria Interna:

- **Ausência de fluxo formal de revisão:** relatórios seguem sem aprovação independente nem segregação de funções entre quem executa e quem revisa.
- **Baixa rastreabilidade:** alterações em achados, status e evidências não deixam trilha auditável nem preservam o histórico entre visitas anteriores.
- **Perda de padronização:** cada unidade é avaliada com critérios diferentes, dificultando o comparativo de evolução, reincidência e nota ao longo do ano.
- **Dificuldade de priorização:** falta visão consolidada de pendências em aberto, valores financeiros recuperados e aderência ao planejamento anual.

O **SGA** resolve esse ciclo unificando operação, revisão, governança e evidências em uma única aplicação com regras de domínio e autorização garantidas no servidor.

## Principais funcionalidades

- **Dashboard executivo:** indicadores consolidados por estágio (`Em elaboração`, `Pendente de revisão`, `Aprovado`, `Concluído`), gráfico de distribuição, pendências abertas e total de recuperações financeiras.
- **Listagem e filtros de auditorias:** busca textual escapada e paginação no servidor (`page`, `size` máx. `100`) com filtros por status, filial e categoria.
- **Execução padronizada (8 colunas):** pré-preenchimento automático a partir do catálogo de atividades padrão (com UUID imutável, passo a passo e versionamento), apoio de POPs em texto puro estruturado e consulta rápida às últimas visitas da unidade.
- **Revisão item a item:** apontamentos vinculados a cada atividade individual com ciclo próprio (`ABERTA → RESPONDIDA → SANADA`), confirmação de leitura e histórico de resposta entre revisor e auditor.
- **Evidências, nota e plano de ação:** upload seguro de anexos (até 10 MB com validação de assinatura mágica), cálculo de nota de `0,0` a `5,0` no domínio, registro de não conformidades, recomendações e plano de ação.
- **Pendências e recuperações financeiras:** rastreamento de apontamentos entre visitas (incluindo reincidência) e registro de valores recuperados por unidade e relatório.
- **Planejamento anual e cronograma:** matriz trimestral (`T1–T4`) de metas planejadas × realizadas por unidade e agenda detalhada de visitas com acompanhamento de situação e dias úteis.
- **Relatórios em PDF:** geração stateless em ReportLab do **Relatório Executivo em paisagem** (8 colunas, capa, equipe, nota, plano de ação e assinatura) e da ficha de programa de trabalho do catálogo, ambos com escape XML obrigatório.

## Capturas de tela

> **Nota:** todos os nomes, unidades, valores, indicadores e apontamentos exibidos nas capturas abaixo são **dados fictícios** criados exclusivamente para demonstração.

### Dashboard executivo
![Dashboard executivo do SGA com KPIs por status, gráfico de distribuição, pendências abertas e recuperações financeiras](./docs/imagens/dashboard.png)

### Lista de auditorias com filtros e paginação
![Tabela de auditorias com filtros por filial, categoria e busca textual, badges de status e notas](./docs/imagens/auditorias.png)

### Revisão item a item por atividade
![Diálogo de revisão item a item exibindo apontamentos nos estados Aberta, Respondida e Sanada com resposta do auditor](./docs/imagens/revisao-item-a-item.png)

### Planejamento anual (matriz T1–T4)
![Matriz de planejamento anual com metas por trimestre e barras de execução por unidade](./docs/imagens/planejamento-anual.png)

### Cronograma de visitas
![Agenda de visitas de auditoria filtrável por trimestre, unidade e situação](./docs/imagens/cronograma-visitas.png)

### Relatório executivo em PDF
![Relatório executivo em PDF gerado no backend com ReportLab em formato A4 paisagem](./docs/imagens/relatorio-pdf.png)

## Arquitetura

A aplicação segue **Clean Architecture**: regras de negócio e cálculos oficiais ficam no núcleo de domínio, isolados de HTTP, ORM e geração de arquivos.

```mermaid
flowchart LR
    U[Usuário / Navegador] --> FE["Frontend SPA<br/>React 19 · TypeScript · Vite · MUI<br/>TanStack Query · React Router"]
    FE -->|"HTTPS / JSON · Bearer JWT<br/>(/api/v1)"| API["Backend FastAPI<br/>Routers · Authorization · Schemas Pydantic v2"]
    API --> SVC["Services<br/>Casos de uso transacionais"]
    SVC --> DOM["Domain<br/>Enums · Máquina de estados · Métricas puras"]
    SVC --> REPO["Repositories<br/>SQLAlchemy 2 (parametrizado)"]
    SVC --> PDF["PDF Engine<br/>ReportLab (stateless + escape XML)"]
    SVC --> ST["Storage de Evidências<br/>UUID fora de pasta pública"]
    REPO --> DB[("PostgreSQL 17")]
    FW["Flyway<br/>backend/flyway/sql/ (V001…V014)"] -.->|"Migrações separadas"| DB
```

| Camada | Diretório | Responsabilidade |
|--------|-----------|------------------|
| **Interface HTTP** | `backend/app/api/v1/`, `schemas/` | Rotas REST `/api/v1`, dependências de papel, DTOs estritos e erros RFC 9457 |
| **Aplicação** | `backend/app/services/` | Casos de uso transacionais: *carregar → validar/autorizar → mutar → persistir → auditar* |
| **Domínio** | `backend/app/domain/` | Máquina de estados, políticas de acesso e cálculos puros (`nota`, `comparativo`, `plano de ação`, `reincidência`) |
| **Infraestrutura** | `backend/app/repositories/`, `models/`, `pdf/` | SQLAlchemy 2, consultas paginadas com escape de `LIKE`, geração de PDF e trilha de auditoria |
| **Banco e migrações** | `backend/flyway/sql/` | Schema versionado no PostgreSQL 17 executado fora do `lifespan` da API (ADR-0006) |
| **Frontend SPA** | `frontend/src/` | React 19, TypeScript, MUI, TanStack Query, React Router e tema escuro responsivo |

### Modelo de dados (PostgreSQL 17 — V001 a V014)

O schema versionado pelo **Flyway** possui **21 tabelas**, com integridade referencial, `CHECK` constraints, numeração anual persistida, trilha *append-only* e `UUID` imutável no catálogo para comparativo histórico entre visitas.

```mermaid
erDiagram
    usuarios ||--o{ usuarios : "gerencia"
    tipos_negocio ||--o{ filiais : "classifica"
    tipos_negocio ||--o{ catalogo_atividades_padrao : "agrupa"
    filiais ||--o{ filial_catalogo_padrao : "define_pacote"
    catalogo_atividades_padrao ||--o{ filial_catalogo_padrao : "compoe_pacote"
    catalogo_atividades_padrao ||--o{ catalogo_atividade_versoes : "versiona"
    catalogo_atividades_padrao ||--o{ catalogo_atividade_peso_historico : "registra_peso"
    usuarios ||--o{ catalogo_atividade_versoes : "altera"
    usuarios ||--o{ catalogo_atividade_peso_historico : "ajusta"

    categorias ||--o{ pops : "organiza"
    usuarios ||--o{ pops : "redige"
    pops ||--o{ passos_pop : "contem"

    categorias ||--o{ auditorias : "classifica"
    filiais ||--o{ auditorias : "recebe"
    usuarios ||--o{ auditorias : "executa_ou_aprova"
    auditorias ||--o{ auditoria_colaboradores : "equipe"
    usuarios ||--o{ auditoria_colaboradores : "participa"
    auditorias ||--o{ atividades_auditoria : "avalia"
    pops ||--o{ atividades_auditoria : "origina"
    catalogo_atividades_padrao ||--o{ atividades_auditoria : "instancia"
    usuarios ||--o{ atividades_auditoria : "realiza"
    atividades_auditoria ||--o{ atividade_anotacoes_revisao : "recebe_revisao"
    usuarios ||--o{ atividade_anotacoes_revisao : "revisa_responde_le"
    auditorias ||--o{ anexos_auditoria : "evidencias"
    usuarios ||--o{ anexos_auditoria : "envia"
    usuarios ||--o{ trilhas_auditoria : "gera_evento"

    filiais ||--o{ pendencias_unidade : "acumula"
    auditorias ||--o{ pendencias_unidade : "origina_ou_soluciona"
    atividades_auditoria ||--o{ pendencias_unidade : "gera_pendencia"
    usuarios ||--o{ pendencias_unidade : "registra"
    filiais ||--o{ recuperacoes_financeiras : "recupera"
    auditorias ||--o{ recuperacoes_financeiras : "apura"
    atividades_auditoria ||--o{ recuperacoes_financeiras : "vincula"
    usuarios ||--o{ recuperacoes_financeiras : "lanca"

    filiais ||--o{ planejamento_anual_unidade : "meta_anual"
    usuarios ||--o{ planejamento_anual_unidade : "atualiza_meta"
    filiais ||--o{ cronograma_visitas : "agenda"
    usuarios ||--o{ cronograma_visitas : "lidera_ou_cria"
    auditorias ||--o{ cronograma_visitas : "executa_visita"

    usuarios {
        int id PK
        string codigo UK
        string username UK
        string role
        int token_version
        bool ativo
        int gerente_id FK
    }
    filiais {
        int id PK
        int codigo UK
        string nome UK
        string cidade
        string uf
        string centro_custo
        int tipo_negocio_id FK
    }
    catalogo_atividades_padrao {
        int id PK
        uuid uuid UK
        int versao
        decimal peso
        bool ativa
        int tipo_negocio_id FK
    }
    auditorias {
        int id PK
        string codigo_relatorio UK
        int ano_exercicio
        string status
        decimal nota_final
        int filial_id FK
        int categoria_id FK
        int realizado_por_id FK
        int aprovado_por_id FK
    }
    atividades_auditoria {
        int id PK
        int auditoria_id FK
        uuid catalogo_atividade_uuid
        string situacao
        decimal horas_gastas
    }
    atividade_anotacoes_revisao {
        int id PK
        int atividade_id FK
        string situacao
        datetime lido_em
    }
    pendencias_unidade {
        int id PK
        int filial_id FK
        int auditoria_origem_id FK
        string situacao
        bool reincidente
    }
    recuperacoes_financeiras {
        int id PK
        int filial_id FK
        int auditoria_id FK
        decimal valor
        date data_recuperacao
    }
    planejamento_anual_unidade {
        int id PK
        int ano
        int filial_id FK
        int t1_planejado
        int t2_planejado
        int t3_planejado
        int t4_planejado
    }
    cronograma_visitas {
        int id PK
        int ano
        int trimestre
        int filial_id FK
        string situacao
    }
    sequencias_relatorio_anual {
        int ano PK
        int ultimo_numero
    }
    trilhas_auditoria {
        int id PK
        string entidade
        int entidade_id
        string acao
        int ator_id FK
    }
```

## Fluxo de estados e matriz de autorização (ADR-0002)

### Máquina de estados do relatório de auditoria

Nenhum endpoint genérico (`PATCH`/`PUT`) aceita alteração direta de `status`. Cada transição possui rota própria, validação de pré-condições e registro em trilha de auditoria *append-only*.

```mermaid
stateDiagram-v2
    state "Relatório de Auditoria" as Auditoria {
        [*] --> EM_ELABORACAO: Abrir (YYYY.NNNN UTC)
        EM_ELABORACAO --> PENDENTE_REVISAO: POST /submeter
        PENDENTE_REVISAO --> EM_ELABORACAO: POST /rejeitar (notas_revisao)
        PENDENTE_REVISAO --> APROVADO: POST /aprovar (revisor != responsável)
        APROVADO --> CONCLUIDO: POST /concluir (contexto)
        CONCLUIDO --> [*]: Imutável
    }

    state "Revisão Item a Item" as Revisao {
        [*] --> ABERTA: Revisor registra apontamento
        ABERTA --> RESPONDIDA: Auditor responde
        ABERTA --> SANADA: Revisor sana
        RESPONDIDA --> SANADA: Revisor valida e sana
        SANADA --> [*]
    }

    state "POP (Procedimento)" as POP {
        [*] --> RASCUNHO
        RASCUNHO --> PENDENTE_REVISAO_POP: Submeter
        PENDENTE_REVISAO_POP --> PUBLICADO: Publicar
        PENDENTE_REVISAO_POP --> RASCUNHO: Devolver
        PUBLICADO --> ARQUIVADO: Arquivar
        ARQUIVADO --> [*]: Histórico preservado
    }
```

- **Bloqueio por estado:** atividades e anexos só podem ser criados, editados ou removidos enquanto a auditoria está `EM_ELABORACAO`.
- **Imutabilidade:** em `CONCLUIDO`, o relatório não aceita mutações nem exclusão física.
- **Numeração persistida:** o código (`YYYY.NNNN`) é gerado e gravado em UTC na abertura, nunca recalculado na leitura.
- **Ciclo de vida dos POPs:** `RASCUNHO → PENDENTE_REVISAO → PUBLICADO → ARQUIVADO` (sem deleção física quando há histórico vinculado).

### Matriz de autorização (borda HTTP + alcance por objeto)

A permissão é validada duas vezes: **por papel na borda HTTP** (`app/api/authorization.py`) e **por alcance do objeto no servidor** (anti-IDOR em services/domain). O frontend nunca é a única barreira.

| Recurso / operação | `AUDITOR` | `MANAGER` | `ADMIN` |
|--------------------|-----------|-----------|---------|
| Ler / editar auditorias, atividades e anexos | Apenas sob sua responsabilidade (`realizado_por_id == user.id`) | Próprias e da sua equipe | Todas |
| Submeter auditoria (`EM_ELABORACAO → PENDENTE_REVISAO`) | Próprias | Próprias e da equipe | Todas |
| Aprovar / rejeitar auditoria | Negado (`403`) | Equipe (vedada autoaprovação) | Todas (override exige justificativa auditada) |
| Concluir auditoria (`APROVADO → CONCLUIDO`) | Próprias | Próprias e da equipe | Todas (conclusão forçada auditada) |
| Revisão item a item (anotações) | Lê, confirma leitura e responde | Cria, responde e sana no alcance | Cria, responde e sana globalmente |
| Cadastros (filiais, categorias, tipos de negócio, catálogo de atividades) | Leitura | Leitura e escrita | Leitura e escrita |
| POPs (criar rascunho / publicar ou arquivar) | Cria rascunho / leitura | Publica, devolve e arquiva | Publica, devolve e arquiva |
| Gestão de usuários e papéis | Negado (`403`) | Leitura da equipe | Criação, edição, redefinição de senha e papel |
| Alterar a própria senha (`PATCH /perfil/senha`) | Própria (com senha atual) | Própria (com senha atual) | Própria (com senha atual) |

Detalhes completos em [`docs/matriz-autorizacao-api.md`](./docs/matriz-autorizacao-api.md) e [`docs/adr/ADR-0002-maquina-de-estados-e-autorizacao-auditorias.md`](./docs/adr/ADR-0002-maquina-de-estados-e-autorizacao-auditorias.md).

## Segurança e controles (ADR-0003, ADR-0009)

- **Senhas e autenticação:** hash `Argon2id` (`pwdlib`), resposta genérica idêntica para usuário inexistente ou senha incorreta e segredo `JWT_SECRET_KEY` (mín. 32 bytes) obrigatório via ambiente.
- **Claims e revogação de JWT:** tokens Bearer de curta duração com validação estrita de `iss`, `aud` e `tv` (`token_version`). Troca de senha, redefinição administrativa ou alteração de papel incrementam `token_version` atomicamente, invalidando imediatamente todos os tokens anteriores sem exigir Redis.
- **Rate limiting:** proteção em memória com teto de entradas e expiração em `/api/v1/auth/login` e `/api/v1/perfil/senha` por IP remoto confiável (`request.client.host`), respondendo `429 Too Many Requests` com `Retry-After` e CORS preservado.
- **Cabeçalhos defensivos:**
  - **API (`SecurityHeadersMiddleware`):** `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`, `Cache-Control: no-store` e `Strict-Transport-Security` (HSTS) em `staging` e `production`.
  - **Frontend (`frontend/nginx.conf`):** `server_tokens off`, `CSP` restritiva (`object-src 'none'`, `frame-ancestors 'none'`, `base-uri 'self'`, `form-action 'self'`), `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy` e `Permissions-Policy`.
- **Uploads seguros:** leitura em stream limitada a `10 MB` (`413 Payload Too Large`), conferência de extensão e assinatura mágica (PDF, PNG, JPEG, WEBP, XLSX, DOCX), armazenamento por UUID fora de diretório estático e download autenticado/autorizado com `Content-Disposition: attachment` e `X-Content-Type-Options: nosniff`.
- **Contratos e prevenção de injeção:** erros sempre em `application/problem+json` (RFC 9457) sem vazamento de stack trace; queries SQLAlchemy parametrizadas; blocos de POP em texto puro (sem HTML cru); escape XML em todos os campos de usuário nos PDFs.

## Qualidade, testes e CI

O pipeline [`.github/workflows/ci.yml`](./.github/workflows/ci.yml) valida cada push e pull request com:

- **Segurança e análise estática (backend):** Gitleaks (histórico e árvore), verificação de ausência de `.env`/chaves privadas, `ruff check` (com regras Bandit `S`), `ruff format --check`, `mypy --strict`, `pip-audit` e geração de **SBOM CycloneDX**.
- **Testes reais com PostgreSQL 17:** matriz Python `3.12` e `3.13`, aplicação e validação das migrações Flyway em banco limpo, suíte `pytest` (domínio, integração HTTP e cenários de abuso/IDOR) com cobertura mínima de **90% de branches**.
- **Frontend:** `tsc -b --noEmit`, `oxlint --deny-warnings`, `npm audit --audit-level=high`, **SBOM CycloneDX**, testes de componentes com **Vitest + Testing Library** e build de produção com **Vite**.
- **Containers:** build multi-stage dos Dockerfiles (`backend/Dockerfile` e `frontend/Dockerfile`) com verificação explícita de execução **não-root**.
- **Cadeia de suprimentos (SBOM):** todas as GitHub Actions são fixadas por **SHA completo** nos workflows, com validação `jq` de SBOM não vazia no CI, publicação anexada às releases em [`.github/workflows/release.yml`](./.github/workflows/release.yml) (tags `v*.*.*`) e varredura semanal agendada de CVEs (`high`/`critical`) via Grype em [`.github/workflows/sbom-scan-agendado.yml`](./.github/workflows/sbom-scan-agendado.yml), abrindo issue automaticamente em caso de falha.

```mermaid
flowchart LR
    PUSH["Push / Pull Request"] --> BE_Q["qualidade-e-seguranca<br/>Gitleaks · Ruff+Bandit<br/>Mypy strict · pip-audit · SBOM"]
    PUSH --> FE_Q["frontend-qualidade<br/>tsc · Oxlint · npm audit<br/>SBOM · Vitest · Vite Build"]
    BE_Q --> PG["backend-postgres-testes<br/>Python 3.12 / 3.13 · PG 17<br/>Flyway · pytest >= 90% branch"]
    BE_Q --> DK["docker-build-check<br/>Multi-stage non-root"]
    FE_Q --> DK

    TAG["Tag v*.*.*"] --> REL["release.yml<br/>SBOM Backend + Frontend<br/>GitHub Release Assets"]
    CRON["Cron semanal<br/>(seg 06:00 UTC)"] --> SCAN["sbom-scan-agendado.yml<br/>Grype high/critical<br/>Issue automática se falhar"]
    REL -.->|"baixa *.cdx.json"| SCAN
```

### Métricas verificadas

| Indicador | Valor atual |
|-----------|-------------|
| Testes backend (`pytest`) | `110 passed, 1 skipped` (catraca mínima de **90%** branch coverage no CI) |
| Testes frontend (Vitest + RTL) | `11` suítes / `35` testes aprovados |
| Análise estática | `0` erros no Mypy (`strict`), `0` warnings no Oxlint, `0` falhas no Ruff |
| Migrações versionadas | `14` scripts Flyway (`V001`–`V014`, 21 tabelas) |
| Workflows e segurança | `3` workflows · `19` referências de GitHub Actions fixadas por SHA completo |

## Como rodar localmente

### Pré-requisitos
- **Docker** (PostgreSQL 17 e Flyway)
- **Python 3.12+** e **Node.js 24 LTS** (ou 20+)

### Subir o ambiente (Windows / PowerShell)

```powershell
copy .env.example .env
# Ajuste senhas e gere JWT_SECRET_KEY com pelo menos 32 caracteres:
# python -c "import secrets; print(secrets.token_urlsafe(48))"
# No Windows, mantenha POSTGRES_PORT=5433 se a porta 5432 estiver reservada.

.\scripts\dev.ps1 -SeedAdmin

# (Opcional) Popular dados 100% fictícios para demonstração (idempotente):
.\backend\.venv\Scripts\python.exe scripts\seed-demo-cadastros.py
```
> O seed de demonstração cria 4 unidades, 3 usuários fictícios (`rafael.monteiro`, `camila.ferreira`, `lucas.andrade`), 8 auditorias nos 4 estados, revisão item a item, pendências, recuperações financeiras, planejamento anual e cronograma usando `SGA_DEMO_SENHA` (ou `SGA_ADMIN_SENHA`) do `.env`. Ele é bloqueado automaticamente quando `ENVIRONMENT=production`.

- **Interface:** http://localhost:5173/
- **API / Swagger (dev):** http://127.0.0.1:8000/api/v1/docs

Guia completo de execução (incluindo execução em abas do terminal e comandos Flyway): [`docs/DEV.md`](./docs/DEV.md).

### Executar lint, tipagem, testes e build

```powershell
# Backend
ruff check backend
ruff format --check backend
mypy --config-file backend/pyproject.toml
pytest backend/tests

# Frontend
npm --prefix frontend run typecheck
npm --prefix frontend run lint
npm --prefix frontend test -- --run
npm --prefix frontend run build
```

## Stack

| Camada | Tecnologias |
|--------|-------------|
| **Backend** | Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2, `psycopg` v3, `pwdlib[argon2]`, PyJWT, ReportLab |
| **Banco de dados** | PostgreSQL 17 (Docker), migrações **Flyway** (`backend/flyway/sql/`) |
| **Frontend** | React 19, TypeScript, Vite, MUI, TanStack Query, React Router |
| **Qualidade** | `pytest`, Vitest, Testing Library, Ruff, Mypy (`strict`), Oxlint, Gitleaks, `pip-audit`, `npm audit`, SBOM CycloneDX |
| **CI / Infra** | GitHub Actions, Docker multi-stage non-root, Nginx |

## Documentação

- **Índice completo:** [`docs/README.md`](./docs/README.md)
- **Arquitetura e Clean Architecture:** [`docs/arquitetura-e-principios.md`](./docs/arquitetura-e-principios.md)
- **Matriz de autorização HTTP:** [`docs/matriz-autorizacao-api.md`](./docs/matriz-autorizacao-api.md)
- **ADRs (decisões arquiteturais):** [`docs/adr/`](./docs/adr/)
- **Design system:** [`docs/design-system.md`](./docs/design-system.md)
- **Fluxo de issues, PR e CI:** [`docs/processo-entrega.md`](./docs/processo-entrega.md)

## Licença

Este projeto está licenciado sob a **Licença MIT** — veja o arquivo [`LICENSE`](./LICENSE) para detalhes.
