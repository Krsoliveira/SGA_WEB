# ADR-0009 — Claims `iss`/`aud` e Revogação de Sessão JWT por `token_version`

- **Status:** Aceita
- **Data:** 2026-12-06

## Contexto

Até a migração `V013`, os tokens JWT de acesso emitidos pelo SGA continham apenas `sub`, `role`, `iat` e `exp`. Dois riscos de segurança foram identificados na auditoria de conformidade:

1. **Ausência de `iss` (issuer) e `aud` (audience):** sem vínculo explícito ao emissor e ao destinatário esperado, tokens assinados poderiam sofrer confusão de contexto caso chaves ou serviços coexistam no futuro.
2. **Ausência de revogação imediata após troca/redefinição de senha ou alteração de papel (`role`):** um token emitido antes de `PATCH /api/v1/perfil/senha` ou `PATCH /api/v1/usuarios/{id}` permanecia aceito até expirar (`exp`), mantendo janela de exposição caso tivesse sido interceptado.

Além disso, `get_current_user` já carrega a linha de `Usuario` no PostgreSQL a cada requisição autenticada para validar `usuario.ativo`.

## Alternativas consideradas

1. **Denylist de `jti` em Redis / cache externo:**
   - *Prós:* permite revogar um único token específico sem invalidar outras sessões do mesmo titular.
   - *Contras:* exige infraestrutura adicional obrigatória (Redis) em todos os ambientes para uma operação que já consulta `usuarios` no PostgreSQL.
2. **Comparar `iat` do token com coluna `senha_alterada_em` (`TIMESTAMPTZ`):**
   - *Prós:* não exige infraestrutura externa.
   - *Contras:* `iat` no padrão JWT tem resolução de segundos inteiros, gerando condição de corrida quando emissão de token e troca de senha ocorrem dentro do mesmo segundo (comum em automação e testes).
3. **Contador monotônico `token_version` (`INTEGER NOT NULL DEFAULT 0`) em `usuarios` + claim `tv`, somado a `iss` e `aud`:**
   - *Prós:* determinístico (imune à resolução de relógio), aproveita a leitura de `Usuario` já realizada em `get_current_user` sem query extra, invalida imediatamente todos os tokens anteriores em troca de senha, redefinição administrativa ou mudança de `role`, e não adiciona dependência de infraestrutura.
   - *Contras:* revoga todas as sessões ativas do titular simultaneamente (comportamento desejável em eventos de credencial/papel).

## Decisão

Vamos adotar a **Alternativa 3**:

1. Adicionar a coluna `token_version INTEGER NOT NULL DEFAULT 0 CHECK (token_version >= 0)` na tabela `usuarios` via migração Flyway `V014__usuarios_token_version.sql`.
2. Incluir e exigir os claims `iss` (`JWT_ISSUER`, padrão `sga-api`), `aud` (`JWT_AUDIENCE`, padrão `sga-web`) e `tv` (`token_version`) na emissão e validação de todos os JWTs.
3. Rejeitar em `get_current_user` qualquer token cujo `tv != usuario.token_version` ou `role != usuario.role`.
4. Incrementar `token_version` atomicamente na própria transação de `alterar_propria_senha` e em `atualizar_usuario_admin` sempre que `nova_senha` for informada ou `role` for alterado.

## Consequências

- **O que melhora:** revogação imediata e determinística de credenciais antigas sem queries adicionais nem nova infraestrutura; proteção contra confusão de token via `iss` e `aud`.
- **O que fica mais caro:** tokens emitidos antes do deploy desta mudança (sem `iss`, `aud` e `tv`) são invalidados imediatamente no rollout, exigindo novo login dos usuários conectados; para rollback da aplicação sem reverter o banco, a coluna `token_version` possui `DEFAULT 0` e não quebra versões anteriores do ORM.
