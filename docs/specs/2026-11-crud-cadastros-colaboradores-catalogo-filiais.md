# Spec: CRUD REST Completo de Colaboradores, Catálogo de Atividades e Filiais

- **Status**: Implementada
- **Data**: 2026-11-27
- **ADRs relacionados**: [ADR-0001](../adr/ADR-0001-stack-fastapi-react-postgresql.md), [ADR-0003](../adr/ADR-0003-seguranca-autenticacao-erros-e-uploads.md)
- **Risco**: Alto (expansão do contrato público `/api/v1`, administração de colaboradores/permissões e múltiplas camadas Backend + Frontend)

## Problema
Os cadastros estruturantes do SGA (Colaboradores, Catálogo de Atividades Padrão e Unidades/Filiais) estavam parciais no padrão REST (`GET /{id}` e `DELETE /{id}` por desativação lógica ausentes) e as interfaces React não permitiam editar registros, atualizar o pacote padrão de atividades de uma filial após a criação, desativar/reativar itens nem gerenciar colaboradores (`/admin/usuarios`).

## Quem usa e o que pode fazer
| Perfil / permissão | Pode |
|---|---|
| `ADMIN` | CRUD completo (listar, detalhar, criar, editar, desativar via `DELETE` e reativar) em Colaboradores, Catálogo de Atividades e Filiais |
| `MANAGER` | CRUD completo em Catálogo de Atividades e Filiais; leitura paginada e detalhe apenas dos colaboradores da própria equipe (`gerente_id == manager.id`) |
| `AUDITOR` | Leitura de Catálogo de Atividades e Filiais para execução de auditorias; sem acesso (`403`) à gestão ou listagem de colaboradores de terceiros |

## Regras de negócio
- **RN-01** O verbo `DELETE` nos endpoints `/api/v1/usuarios/{id}`, `/api/v1/catalogo-atividades-padrao/{id}` e `/api/v1/filiais/{id}` nunca apaga fisicamente o registro: executa desativação lógica (`ativo = false` / `ativa = false`), registra trilha de auditoria (`DESATIVAR_*`) e retorna `200 OK` com o recurso atualizado.
- **RN-02** Um `ADMIN` não pode desativar a própria conta (`DELETE` ou `PATCH` em si mesmo) nem desativar o último `ADMIN` ativo do sistema (`422`).
- **RN-03** A consulta e listagem de Filiais (`FilialOutput`) deve expor `catalogo_padrao_ids: list[int]` (IDs ordenados das atividades padrão vinculadas à unidade).
- **RN-04** A atualização de Filial (`PATCH /api/v1/filiais/{id}`) deve permitir atualizar `catalogo_padrao_ids` (mínimo 1 atividade ativa pertencente ao `tipo_negocio_id` efetivo da unidade). Se o `tipo_negocio_id` da filial mudar para outro segmento, `catalogo_padrao_ids` compatível com o novo tipo deve ser validado.
- **RN-05** Os endpoints `GET /api/v1/catalogo-atividades-padrao/{id}` e `GET /api/v1/filiais/{id}` retornam `200 OK` com o recurso ou `404` (`application/problem+json`) quando inexistente.

## Critérios de aceite
- **CA-01** (RN-01, RN-02) Dado um `ADMIN` autenticado e um colaborador ativo, quando envia `DELETE /api/v1/usuarios/{id}`, então recebe `200` com `ativo: false` e trilha `DESATIVAR_USUARIO`; quando tenta `DELETE` na própria conta, recebe `422`.
- **CA-02** (RN-01, RN-05) Dado um gestor (`ADMIN` ou `MANAGER`), quando consulta `GET /api/v1/catalogo-atividades-padrao/{id}` e envia `DELETE /api/v1/catalogo-atividades-padrao/{id}`, então recebe `200` com `ativa: false` e o registro permanece no banco com trilha `DESATIVAR_CATALOGO_ATIVIDADE`.
- **CA-03** (RN-01, RN-03, RN-04, RN-05) Dado uma filial criada com pacote inicial `[A]`, quando um gestor consulta `GET /api/v1/filiais/{id}`, atualiza `catalogo_padrao_ids` para `[A, B]` via `PATCH` e depois envia `DELETE /api/v1/filiais/{id}`, então `catalogo_padrao_ids` reflete `[A, B]` e o `DELETE` desativa a filial (`ativa: false`) com trilha `DESATIVAR_FILIAL`.
- **CA-04** (RN-01..RN-04) Dado as telas `/admin/usuarios`, `/admin/catalogo-atividades` e `/admin/filiais`, quando o usuário autorizado filtra, edita ou aciona a desativação com confirmação, então a interface atualiza o estado via API REST sem perder acessibilidade (WCAG 2.2 AA).

## Contrato e dados
- Endpoints novos:
  - `DELETE /api/v1/usuarios/{usuario_id}` → `200 OK` (`UsuarioOutput`)
  - `GET /api/v1/catalogo-atividades-padrao/{catalogo_id}` → `200 OK` (`CatalogoAtividadePadraoOutput`)
  - `DELETE /api/v1/catalogo-atividades-padrao/{catalogo_id}` → `200 OK` (`CatalogoAtividadePadraoOutput`)
  - `GET /api/v1/filiais/{filial_id}` → `200 OK` (`FilialOutput`)
  - `DELETE /api/v1/filiais/{filial_id}` → `200 OK` (`FilialOutput`)
- Campos adicionados (contrato só cresce):
  - `FilialOutput.catalogo_padrao_ids: list[int]`
  - `FilialUpdateRequest.catalogo_padrao_ids: list[int] | None`
- Migração: nenhuma (schema `V001`–`V007` já contempla `ativo`/`ativa` e `filial_catalogo_padrao`).

## Fora de escopo
- Exclusão física (`HARD DELETE`) de colaboradores, atividades de catálogo ou filiais.
- Autoatendimento de troca da própria senha pelo auditor (`/perfil/senha`, tratado em entrega própria).

## Rastreabilidade
| Critério | Teste |
|---|---|
| CA-01 | `backend/tests/test_auth_e_cadastros.py::test_ca01_delete_usuario_desativa_e_bloqueia_auto_desativacao` |
| CA-02 | `backend/tests/test_auth_e_cadastros.py::test_ca02_crud_rest_catalogo_get_detalhe_e_delete_desativacao` |
| CA-03 | `backend/tests/test_auth_e_cadastros.py::test_ca03_crud_rest_filial_get_patch_pacote_e_delete_desativacao` |
| CA-04 | `frontend/src/pages/admin/CatalogoAtividadesPage.test.tsx`, `frontend/src/pages/admin/UsuariosPage.test.tsx` |
