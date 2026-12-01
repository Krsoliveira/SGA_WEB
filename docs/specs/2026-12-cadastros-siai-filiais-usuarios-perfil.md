# Spec: Enriquecimento SIAI de Filiais, Colaboradores e Troca de Senha (/perfil/senha)

- **Status**: Implementada
- **Data**: 2026-12-01
- **Issue**: #8
- **ADRs relacionados**: [ADR-0001](../adr/ADR-0001-stack-fastapi-react-postgresql.md), [ADR-0003](../adr/ADR-0003-seguranca-autenticacao-erros-e-uploads.md), [ADR-0006](../adr/ADR-0006-migracoes-banco-flyway.md)
- **Risco**: Alto (migração Flyway `V008`, expansão aditiva de `/api/v1/filiais` e `/api/v1/usuarios`, dados funcionais de colaboradores e autoatendimento de troca de senha)

## Problema
As unidades (`filiais`) ainda não armazenavam `uf`, `gestor_nome`, `gestor_tratamento`, `centro_custo` nem a marcação de atividade `obrigatoria` no pacote padrão (necessários para a capa e execução do relatório oficial espelhado do SIAI). Os colaboradores (`usuarios`) não possuíam `cargo_funcional` nem `data_admissao`, e o endpoint existente `PATCH /api/v1/perfil/senha` ainda não tinha tela no frontend (Issue #8).

## Quem usa e o que pode fazer
| Perfil / permissão | Pode |
|---|---|
| `ADMIN` | Cadastrar e editar `uf`, `gestor_nome`, `gestor_tratamento`, `centro_custo` e `obrigatoria` em Filiais; cadastrar e editar `cargo_funcional` e `data_admissao` em Colaboradores; alterar a própria senha em `/perfil/senha` |
| `MANAGER` | Cadastrar e editar os campos SIAI e obrigatoriedade de pacote em Filiais; alterar a própria senha em `/perfil/senha` |
| `AUDITOR` | Alterar exclusivamente a própria senha em `/perfil/senha` mediante senha atual |

## Regras de negócio
- **RN-01** Todos os novos campos em `filiais` (`uf`, `gestor_nome`, `gestor_tratamento`, `centro_custo`) e `usuarios` (`cargo_funcional`, `data_admissao`) são opcionais e retrocompatíveis com clientes existentes.
- **RN-02** Quando `uf` for informada em `Filial`, deve ser normalizada para maiúscula e conter exatamente 2 letras (`^[A-Z]{2}$`), validada tanto no Pydantic (`422`) quanto em `CHECK` no PostgreSQL 17.
- **RN-03** Em `filial_catalogo_padrao`, a coluna `obrigatoria` possui padrão `TRUE`. O envio de `catalogo_itens` (`[{ catalogo_atividade_id, obrigatoria }]`) define a obrigatoriedade por atividade; o envio apenas de `catalogo_padrao_ids` mantém todas como obrigatórias (`TRUE`).
- **RN-04** A troca da própria senha em `/perfil/senha` exige comprovação da senha atual no servidor (`PATCH /api/v1/perfil/senha`), força mínima (mín. 8 caracteres, letra e número) e proibição de reutilizar a senha atual.

## Critérios de aceite
- **CA-01** (RN-01, RN-02, RN-03) Dado um gestor (`ADMIN`/`MANAGER`), quando cria ou atualiza uma filial com `uf`, `gestor_nome`, `gestor_tratamento`, `centro_custo` e `catalogo_itens` com atividade opcional (`obrigatoria: false`), então recebe `201`/`200` com todos os campos persistidos; quando informa `uf` inválida (ex.: `"GO1"`), recebe `422`.
- **CA-02** (RN-01) Dado um `ADMIN`, quando cria ou atualiza um colaborador com `cargo_funcional` e `data_admissao`, então os valores são persistidos e devolvidos em `UsuarioOutput`.
- **CA-03** (RN-04) Dado qualquer usuário autenticado em `/perfil/senha`, quando submete nova senha divergente da confirmação ou igual à atual, a UI bloqueia o envio; quando submete credenciais válidas, chama `PATCH /api/v1/perfil/senha` e exibe confirmação de sucesso.

## Contrato e dados
- **Migração:** `backend/flyway/sql/V008__enriquecer_filiais_e_usuarios_siai.sql` (apenas `ALTER TABLE ... ADD COLUMN` aditivo e `CHECK` de UF).
- **Contrato `/api/v1` (estritamente aditivo):**
  - `FilialOutput`, `FilialCreateRequest`, `FilialUpdateRequest`: `uf`, `gestor_nome`, `gestor_tratamento`, `centro_custo`, `catalogo_itens` (mantendo `catalogo_padrao_ids`).
  - `UsuarioOutput`, `UsuarioCreateRequest`, `UsuarioAdminUpdateRequest`: `cargo_funcional`, `data_admissao`.
  - Endpoint consumido pela nova tela: `PATCH /api/v1/perfil/senha` (`204 No Content`).

## Dados pessoais (LGPD)
- `cargo_funcional`, `data_admissao` e `gestor_nome` são dados funcionais corporativos (não sensíveis), opcionais, protegidos por RBAC e nunca gravados em logs. Base legal (arts. 7º da Lei 13.709/2018) e prazos de retenção permanecem registrados como pendência normativa da organização.
