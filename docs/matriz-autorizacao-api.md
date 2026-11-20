# Matriz de autorização na borda HTTP (R1)

Complementa autorização **por objeto** nos services/domain. Atualizado com `app/api/authorization.py`.

Legenda: **Auth** = token válido; **Admin** = `ADMIN`; **Gestor** = `MANAGER` ou `ADMIN`; **Todos** = qualquer autenticado; alcance/estado validado no service.

| Rota / método | Borda (papel) | Service (alcance) |
|---------------|---------------|-------------------|
| `POST/PATCH /usuarios` | Admin | Regras admin (último admin, equipe) |
| `GET /usuarios`, `GET /usuarios/{id}` | Auth | Admin ou gestor conforme alçada |
| `POST/PATCH /filiais`, `/categorias` | Gestor | Duplicidade, trilha, tipo de negócio ativo em filiais |
| `GET /filiais`, `/categorias` | Auth | Leitura operacional |
| `POST/PATCH /tipos-negocio`, `/catalogo-atividades-padrao` | Gestor | Unicidade, UUID imutável, histórico de peso |
| `GET /tipos-negocio`, `/catalogo-atividades-padrao`, `…/historico-peso` | Auth | Leitura operacional |
| `POST /pops/{id}/publicar\|devolver\|arquivar` | Gestor | POP em estado válido |
| `POST/PATCH/PUT/DELETE /pops` (demais) | Auth | Autor ou gestor (domain) |
| `/auditorias/*` | Auth | ADR-0002 (alcance + estado) |
| `POST /auth/login` | Público | Rate limit |

Nova rota sensível: declarar `Depends` em `authorization.py` **e** validar objeto no service.