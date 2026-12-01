# Spec: PTA Versionado no Catálogo de Atividades, Textos-Modelo e PDF PTA001

- **Status**: Implementada
- **Data**: 2026-12-01
- **Issue**: #7
- **ADRs relacionados**: [ADR-0001](../adr/ADR-0001-stack-fastapi-react-postgresql.md), [ADR-0003](../adr/ADR-0003-seguranca-autenticacao-erros-e-uploads.md), [ADR-0006](../adr/ADR-0006-migracoes-banco-flyway.md)
- **Risco**: Alto (migração Flyway `V009`, nova tabela de versionamento `catalogo_atividade_versoes`, novos endpoints `/versoes` e `/pta-pdf`)

## Problema
O Catálogo de Atividades Padrão armazenava apenas `titulo`, `descricao` e `peso`, sem os metadados normativos do Programa de Trabalho de Auditoria (PTA) do SIAI (`objetivo`, `risco`, `norma`, `sistema`, `passo_a_passo`), sem os textos-modelo (`teste_modelo`, `extensao_modelo`, `criterio_modelo`, `observacao_modelo`), sem histórico de versões do texto e sem emissão da ficha oficial em PDF (`PTA001`).

## Quem usa e o que pode fazer
| Perfil / permissão | Pode |
|---|---|
| `ADMIN` / `MANAGER` | Criar e editar atividades do catálogo com todos os campos do PTA e textos-modelo (gerando snapshot automático de versão), consultar histórico de versões e baixar o PDF `PTA001` |
| `AUDITOR` | Consultar detalhes do catálogo, visualizar histórico de versões e baixar o PDF `PTA001` (sem permissão de escrita: `403`) |

## Regras de negócio
- **RN-01** Toda atividade de catálogo nasce com `versao = 1` e campos normativos/textos-modelo opcionais (retrocompatível).
- **RN-02** Ao atualizar via `PATCH /api/v1/catalogo-atividades-padrao/{id}` qualquer campo de conteúdo do PTA (`titulo`, `descricao`, `objetivo`, `risco`, `norma`, `sistema`, `passo_a_passo`, `teste_modelo`, `extensao_modelo`, `criterio_modelo`, `observacao_modelo`) com valor efetivamente diferente, o serviço grava o snapshot da versão anterior em `catalogo_atividade_versoes` e incrementa `versao += 1` na mesma transação.
- **RN-03** Todo texto do PTA é armazenado como texto puro (nunca HTML cru) e todo texto renderizado no PDF `PTA001` passa por escape XML (`xml.sax.saxutils.escape`).
- **RN-04** O endpoint `GET /api/v1/catalogo-atividades-padrao/{id}/pta-pdf` retorna `application/pdf` com `Content-Disposition: attachment` e `X-Content-Type-Options: nosniff`.

## Critérios de aceite
- **CA-01** (RN-01, RN-02) Dado um gestor, quando cria uma atividade de catálogo com metadados normativos e textos-modelo e depois edita `teste_modelo` via `PATCH`, então `versao` passa de `1` para `2` e `GET /catalogo-atividades-padrao/{id}/versoes` retorna o snapshot da versão `1` com o autor.
- **CA-02** (RN-03, RN-04) Dado um usuário autenticado, quando chama `GET /catalogo-atividades-padrao/{id}/pta-pdf` para uma atividade contendo caracteres `<>&"`, então recebe `200 OK` com cabeçalho `%PDF-`, `Content-Disposition: attachment` e `X-Content-Type-Options: nosniff`.
- **CA-03** (RN-01..RN-04) Na tela `/admin/catalogo-atividades`, o gestor consegue editar os campos normativos e textos-modelo em abas, abrir o histórico de versões e acionar o download do PDF `PTA001`.
