# Spec: Execução da Auditoria — 8 Colunas SIAI, Pré-preenchimento PTA, Equipe e 2 Últimas Visitas

- **Status**: Implementada
- **Data**: 2026-12-01
- **Issue**: #4 (parte 1 — execução e 8 colunas SIAI; evidências UI + PDF executivo entram no PR-5)
- **ADRs relacionados**: [ADR-0002](../adr/ADR-0002-maquina-de-estados-e-autorizacao-auditorias.md), [ADR-0006](../adr/ADR-0006-migracoes-banco-flyway.md)
- **Risco**: Alto (migração Flyway `V010`, nova tabela `auditoria_colaboradores`, pré-preenchimento automático a partir do PTA e novo endpoint `/historico-visitas`)

## Problema
Na execução da auditoria, as atividades ainda não traziam os campos complementares das 8 colunas oficiais do SIAI (`periodo_abrangido`, `horas_gastas`), os textos-modelo do PTA (`V009`) não eram copiados automaticamente na abertura da auditoria, não existia vínculo de **Equipe Participante** (`auditoria_colaboradores`) nem textos de capa (`texto_introdutorio`, `sugestoes_orientacoes`), e o auditor não conseguia consultar rapidamente a **última e penúltima visitas** da mesma atividade na unidade.

## Regras de negócio
- **RN-01** Ao abrir uma auditoria ou incluir atividade extra do catálogo, os campos `testes_realizados`, `extensao_exames` (limitado a 200 chars se necessário), `criterio_amostragem` e `observacao_resumo` são pré-preenchidos automaticamente a partir de `teste_modelo`, `extensao_modelo`, `criterio_modelo` e `observacao_modelo` do item de catálogo.
- **RN-02** `texto_introdutorio`, `sugestoes_orientacoes` e `equipe_participante_ids` só podem ser alterados via `PATCH /api/v1/auditorias/{id}` enquanto a auditoria está `EM_ELABORACAO`, respeitando alcance anti-IDOR.
- **RN-03** `horas_gastas` em `atividades_auditoria` deve ser `>= 0` quando informada (`422` se negativa; `CHECK` no PostgreSQL 17).
- **RN-04** `GET /api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/historico-visitas` valida alcance anti-IDOR na auditoria pai e retorna até 2 execuções anteriores mais recentes (por `data_inicio DESC, id DESC`, excluindo a auditoria atual) do mesmo `catalogo_atividade_uuid` naquela `filial_id`.

## Critérios de aceite
- **CA-01** (RN-01, RN-03) Dado um item de catálogo com textos-modelo preenchidos, quando uma auditoria é aberta para a filial, a atividade criada já nasce pré-preenchida com os textos-modelo do PTA e aceita atualização de `periodo_abrangido` e `horas_gastas` (rejeitando `horas_gastas < 0` com `422`).
- **CA-02** (RN-02) Dado uma auditoria `EM_ELABORACAO`, quando o responsável/gestor envia `PATCH /api/v1/auditorias/{id}` com `texto_introdutorio`, `sugestoes_orientacoes` e `equipe_participante_ids`, os dados são persistidos e devolvidos em `AuditoriaDetalheOutput`; fora de `EM_ELABORACAO`, recebe `422`.
- **CA-03** (RN-04) Dado 3 auditorias na mesma filial contendo a mesma atividade (`catalogo_atividade_uuid`), quando o auditor consulta `/historico-visitas` na 3ª auditoria, recebe as 2 anteriores ordenadas da mais recente (última) para a penúltima; outro auditor fora do escopo recebe `403`.
