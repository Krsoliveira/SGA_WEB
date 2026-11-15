# ADR-0003: Controles de segurança — autenticação, erros RFC 9457, eliminação de XSS e proteção de uploads

- **Status:** Aceito
- **Data:** 2026-11-03

## Contexto

A revisão inicial do código legado identificou cinco falhas estruturais graves:
1. Escalonamento de privilégio na edição de perfil (`Auditor` promovendo-se a `Admin` por mass assignment).
2. Ausência total de CSRF em formulários autenticados por cookie e fallback hardcoded para `SECRET_KEY`.
3. Stored XSS em blocos de POP (`{{ passo.conteudo | safe }}` combinado a endpoint JSON sem autorização nem sanitização) e falta de escape XML no gerador de PDF ReportLab.
4. Vazamento de exceções internas (`str(e)`) ao usuário final.
5. Upload de anexos sem limite de bytes, sem verificação de tipo real e entrega sem checagem de acesso ao relatório.

## Alternativas consideradas

1. **Autenticação por cookie de sessão tradicional:** exige sincronização rigorosa de tokens CSRF e `SameSite`/`Secure` entre SPA e API.
2. **Token Bearer JWT de curta duração no cabeçalho `Authorization` + DTOs estritos por operação + Problem Details (RFC 9457):** dispensa estado de sessão e CSRF em chamadas de API (mantendo CORS restrito às origens conhecidas), separa claramente contratos de autoedição de perfil vs. administração de usuários e padroniza tratamento de erros no cliente.

## Decisão

Adotar a **Alternativa 2** com os seguintes controles obrigatórios:
1. **Autenticação e senhas:** senhas com hash `Argon2id`; token JWT assinado com segredo obrigatório via variável de ambiente (`JWT_SECRET_KEY` ≥ 32 bytes) e expiração curta; rota `/api/v1/perfil/senha` separada de `/api/v1/admin/usuarios/{id}` (autoedição jamais aceita `role`, `codigo` ou `gerente_id`).
2. **Rate limiting:** aplicado em `/api/v1/auth/login` usando o endereço remoto confiável da conexão (`request.client.host`, ignorando `X-Forwarded-For` não confiável), com limite de entradas e expiração no mapa em memória, respondendo `429 Too Many Requests` com cabeçalho `Retry-After` e CORS preservado.
3. **Erros padronizados:** todas as falhas HTTP (`400`, `401`, `403`, `404`, `409`, `413`, `422`, `429`, `500`) retornam `application/problem+json` (RFC 9457) incluindo `type`, `title`, `status`, `detail` e `instance`, sem detalhes internos de banco ou stack trace.
4. **Conteúdo seguro em POPs e PDF:** blocos de POP trafegam apenas texto puro com tipo semântico (`TEXTO`, `ALERTA`, `TITULO_SECAO`) renderizado por componentes React; o gerador de PDF escapa todo texto de usuário com `xml.sax.saxutils.escape` antes de instanciar `Paragraph` e não utiliza variáveis globais mutáveis.
5. **Uploads seguros:** leitura em stream com corte em `10 MB` (`413 Payload Too Large` sem exigir `Content-Length` prévio), validação de extensão e assinatura mágica dos primeiros bytes, armazenamento com UUID fora de pasta pública e download autenticado/autorizado por relatório com `Content-Disposition: attachment` e `X-Content-Type-Options: nosniff`.

## Consequências

- **Positivas:** elimina integralmente as vulnerabilidades críticas/altas mapeadas e estabelece contrato previsível de erros e limites para o frontend corporativo.
- **Negativas / Cuidados:** se no futuro o token migrar do cabeçalho `Authorization` para cookie, a proteção CSRF deverá ser obrigatoriamente reintroduzida.

