from datetime import UTC, datetime, timedelta
from pathlib import Path

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.cli import executar_seed_admin
from app.cli import main as cli_main
from app.core.config import Settings, get_settings
from app.core.database import get_engine, get_session_factory
from app.core.errors import PROBLEM_JSON_MEDIA_TYPE, LimiteDeRequisicoesError
from app.core.rate_limit import SlidingWindowRateLimiter
from app.core.security import MENSAGEM_CREDENCIAIS_INVALIDAS, criar_access_token, gerar_hash_senha
from app.domain.enums import Role
from app.models import Base
from app.models.entities import TrilhaAuditoria, Usuario


def _criar_usuario_fixture(
    session: Session,
    *,
    codigo: str,
    username: str,
    nome_completo: str,
    senha: str,
    role: Role,
    ativo: bool = True,
    gerente_id: int | None = None,
) -> Usuario:
    usuario = Usuario(
        codigo=codigo,
        username=username,
        nome_completo=nome_completo,
        senha_hash=gerar_hash_senha(senha),
        role=role,
        ativo=ativo,
        gerente_id=gerente_id,
    )
    session.add(usuario)
    session.commit()
    session.refresh(usuario)
    return usuario


def _headers_auth(usuario: Usuario, settings: Settings) -> dict[str, str]:
    token, _ = criar_access_token(
        usuario_id=usuario.id,
        role=usuario.role,
        token_version=usuario.token_version,
        settings=settings,
    )
    return {"Authorization": f"Bearer {token}"}


def test_login_fluxo_completo_e_mensagens_identicas_anti_enumeracao(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    ativo = _criar_usuario_fixture(
        db_session,
        codigo="AUD-101",
        username="auditor.sintetico",
        nome_completo="Auditor Sintético Um",
        senha="SenhaForte123",
        role=Role.AUDITOR,
    )
    _criar_usuario_fixture(
        db_session,
        codigo="AUD-102",
        username="inativo.sintetico",
        nome_completo="Conta Desativada Teste",
        senha="SenhaForte123",
        role=Role.AUDITOR,
        ativo=False,
    )

    # 1. Caminho feliz por código (case-insensitive)
    resp_ok = api_client.post(
        "/api/v1/auth/login",
        json={"identificador": " aud-101 ", "senha": "SenhaForte123"},
    )
    assert resp_ok.status_code == 200
    corpo = resp_ok.json()
    assert corpo["token_type"] == "bearer"
    assert corpo["expires_in"] == 1800
    assert corpo["usuario"]["codigo"] == "AUD-101"
    assert "senha_hash" not in corpo["usuario"]

    trilhas = list(db_session.scalars(select(TrilhaAuditoria)).all())
    assert len(trilhas) == 1
    assert trilhas[0].acao == "LOGIN_SUCESSO"
    assert trilhas[0].entidade_id == ativo.id

    # 2. Anti-enumeração: código inexistente, senha incorreta e conta inativa têm resposta idêntica
    resp_inexistente = api_client.post(
        "/api/v1/auth/login",
        json={"identificador": "NAO-EXISTE", "senha": "SenhaForte123"},
    )
    resp_senha_errada = api_client.post(
        "/api/v1/auth/login",
        json={"identificador": "auditor.sintetico", "senha": "SenhaErrada999"},
    )
    resp_inativo = api_client.post(
        "/api/v1/auth/login",
        json={"identificador": "inativo.sintetico", "senha": "SenhaForte123"},
    )

    for resp in (resp_inexistente, resp_senha_errada, resp_inativo):
        assert resp.status_code == 401
        assert resp.headers["content-type"].startswith(PROBLEM_JSON_MEDIA_TYPE)
        assert resp.headers.get("www-authenticate") == "Bearer"
        assert resp.json()["detail"] == MENSAGEM_CREDENCIAIS_INVALIDAS

    # 3. Barreiras de validação de token em rota protegida (/api/v1/perfil)
    assert api_client.get("/api/v1/perfil").status_code == 401
    assert (
        api_client.get("/api/v1/perfil", headers={"Authorization": "Basic abc123"}).status_code
        == 401
    )
    assert (
        api_client.get(
            "/api/v1/perfil", headers={"Authorization": "Bearer token.invalido.aqui"}
        ).status_code
        == 401
    )

    # Token expirado
    token_expirado, _ = criar_access_token(
        usuario_id=ativo.id,
        role=ativo.role,
        settings=test_settings,
        agora=datetime.now(UTC) - timedelta(hours=2),
    )
    assert (
        api_client.get(
            "/api/v1/perfil", headers={"Authorization": f"Bearer {token_expirado}"}
        ).status_code
        == 401
    )

    # Token com claims malformados (sub não numérico e role inexistente)
    segredo = test_settings.jwt_secret_key.get_secret_value()
    agora_ts = int(datetime.now(UTC).timestamp())
    claims_base = {
        "tv": 0,
        "iss": test_settings.jwt_issuer,
        "aud": test_settings.jwt_audience,
        "iat": agora_ts,
        "exp": agora_ts + 600,
    }
    token_sub_invalido = jwt.encode(
        {**claims_base, "sub": "abc", "role": "AUDITOR"},
        segredo,
        algorithm="HS256",
    )
    token_role_invalido = jwt.encode(
        {**claims_base, "sub": str(ativo.id), "role": "SUPERROOT"},
        segredo,
        algorithm="HS256",
    )
    assert (
        api_client.get(
            "/api/v1/perfil", headers={"Authorization": f"Bearer {token_sub_invalido}"}
        ).status_code
        == 401
    )
    assert (
        api_client.get(
            "/api/v1/perfil", headers={"Authorization": f"Bearer {token_role_invalido}"}
        ).status_code
        == 401
    )

    # Conta desativada após emissão do token perde acesso imediatamente
    headers_validos = _headers_auth(ativo, test_settings)
    assert api_client.get("/api/v1/perfil", headers=headers_validos).status_code == 200
    ativo.ativo = False
    db_session.commit()
    assert api_client.get("/api/v1/perfil", headers=headers_validos).status_code == 401


def test_rate_limit_login_bloqueia_com_429_retry_after_e_ignora_x_forwarded_for(
    api_client: TestClient,
) -> None:
    # Varia X-Forwarded-For em cada tentativa para provar que o servidor NÃO confia nesse header
    for indice in range(5):
        resp = api_client.post(
            "/api/v1/auth/login",
            json={"identificador": "qualquer", "senha": "SenhaErrada123"},
            headers={"X-Forwarded-For": f"198.51.100.{indice + 1}"},
        )
        assert resp.status_code == 401

    bloqueado = api_client.post(
        "/api/v1/auth/login",
        json={"identificador": "qualquer", "senha": "SenhaErrada123"},
        headers={"X-Forwarded-For": "203.0.113.250"},
    )
    assert bloqueado.status_code == 429
    assert bloqueado.headers["content-type"].startswith(PROBLEM_JSON_MEDIA_TYPE)
    assert int(bloqueado.headers["Retry-After"]) >= 1
    assert bloqueado.json()["status"] == 429


def test_sliding_window_rate_limiter_expiracao_e_teto_de_chaves() -> None:
    relogio = [100.0]
    limiter = SlidingWindowRateLimiter(
        max_attempts=2,
        window_seconds=30.0,
        max_keys=3,
        clock=lambda: relogio[0],
    )

    limiter.verificar_e_registrar("10.0.0.1")
    limiter.verificar_e_registrar("10.0.0.1")
    with pytest.raises(LimiteDeRequisicoesError) as exc_info:
        limiter.verificar_e_registrar("10.0.0.1")
    assert exc_info.value.status_code == 429
    assert int(exc_info.value.headers["Retry-After"]) == 30

    # Teto de chaves em memória: inserir 4 IPs distintos mantém no máximo 3 chaves
    limiter.verificar_e_registrar("10.0.0.2")
    limiter.verificar_e_registrar("10.0.0.3")
    limiter.verificar_e_registrar("10.0.0.4")
    assert limiter.total_chaves_ativas == 3

    # Avançando o relógio além da janela, as chaves antigas expiram e liberam nova tentativa
    relogio[0] = 135.0
    limiter.verificar_e_registrar("10.0.0.1")
    assert limiter.total_chaves_ativas == 1


def test_perfil_troca_propria_senha_e_bloqueia_mass_assignment(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    auditor = _criar_usuario_fixture(
        db_session,
        codigo="AUD-200",
        username="auditor.perfil",
        nome_completo="Auditor Perfil Teste",
        senha="SenhaInicial1",
        role=Role.AUDITOR,
    )
    hash_original = auditor.senha_hash
    headers = _headers_auth(auditor, test_settings)

    # Tentativa de mass assignment / escalonamento enviando role="ADMIN" no endpoint de perfil
    resp_mass = api_client.patch(
        "/api/v1/perfil/senha",
        headers=headers,
        json={
            "senha_atual": "SenhaInicial1",
            "nova_senha": "NovaSenhaForte2",
            "role": "ADMIN",
        },
    )
    assert resp_mass.status_code == 422
    db_session.expire_all()
    auditor_recarregado = db_session.get(Usuario, auditor.id)
    assert auditor_recarregado is not None
    assert auditor_recarregado.role == Role.AUDITOR
    assert auditor_recarregado.senha_hash == hash_original

    # Senha atual incorreta -> 400 e hash permanece inalterado
    resp_errada = api_client.patch(
        "/api/v1/perfil/senha",
        headers=headers,
        json={"senha_atual": "Incorreta999", "nova_senha": "NovaSenhaForte2"},
    )
    assert resp_errada.status_code == 400
    db_session.expire_all()
    assert db_session.get(Usuario, auditor.id).senha_hash == hash_original  # type: ignore[union-attr]

    # Nova senha igual à atual ou fraca -> 422
    assert (
        api_client.patch(
            "/api/v1/perfil/senha",
            headers=headers,
            json={"senha_atual": "SenhaInicial1", "nova_senha": "SenhaInicial1"},
        ).status_code
        == 422
    )
    assert (
        api_client.patch(
            "/api/v1/perfil/senha",
            headers=headers,
            json={"senha_atual": "SenhaInicial1", "nova_senha": "semnumeros"},
        ).status_code
        == 422
    )

    # Troca legítima -> 204, grava trilha sem expor senha e autentica apenas com a nova senha
    resp_ok = api_client.patch(
        "/api/v1/perfil/senha",
        headers=headers,
        json={"senha_atual": "SenhaInicial1", "nova_senha": "NovaSenhaForte2"},
    )
    assert resp_ok.status_code == 204

    trilha = db_session.scalar(
        select(TrilhaAuditoria).where(TrilhaAuditoria.acao == "ALTERAR_PROPRIA_SENHA")
    )
    assert trilha is not None
    assert "NovaSenhaForte2" not in str(trilha.detalhes)

    assert (
        api_client.post(
            "/api/v1/auth/login",
            json={"identificador": "AUD-200", "senha": "SenhaInicial1"},
        ).status_code
        == 401
    )
    assert (
        api_client.post(
            "/api/v1/auth/login",
            json={"identificador": "AUD-200", "senha": "NovaSenhaForte2"},
        ).status_code
        == 200
    )


def test_gestao_usuarios_autorizacao_alcance_equipe_e_protecao_ultimo_admin(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    admin = _criar_usuario_fixture(
        db_session,
        codigo="ADM-001",
        username="admin.um",
        nome_completo="Admin Principal",
        senha="SenhaAdmin123",
        role=Role.ADMIN,
    )
    gerente_a = _criar_usuario_fixture(
        db_session,
        codigo="GER-001",
        username="gerente.a",
        nome_completo="Gerente Regional A",
        senha="SenhaGerente123",
        role=Role.MANAGER,
    )
    auditor_equipe_a = _criar_usuario_fixture(
        db_session,
        codigo="AUD-301",
        username="auditor.equipe.a",
        nome_completo="Auditor Equipe A",
        senha="SenhaAuditor123",
        role=Role.AUDITOR,
        gerente_id=gerente_a.id,
    )
    auditor_externo = _criar_usuario_fixture(
        db_session,
        codigo="AUD-302",
        username="auditor.externo",
        nome_completo="Auditor Outra Equipe",
        senha="SenhaAuditor123",
        role=Role.AUDITOR,
    )

    headers_admin = _headers_auth(admin, test_settings)
    headers_gerente = _headers_auth(gerente_a, test_settings)
    headers_auditor = _headers_auth(auditor_equipe_a, test_settings)

    payload_valido_criacao = {
        "codigo": "AUD-399",
        "nome_completo": "Novo Auditor Sintético",
        "username": "novo.auditor",
        "senha": "SenhaValida123",
        "role": "AUDITOR",
        "gerente_id": gerente_a.id,
    }

    # 1. AUDITOR com payload válido recebe 403 em listagem, criação, edição e detalhe alheio
    assert api_client.get("/api/v1/usuarios", headers=headers_auditor).status_code == 403
    assert (
        api_client.post(
            "/api/v1/usuarios", headers=headers_auditor, json=payload_valido_criacao
        ).status_code
        == 403
    )
    assert (
        api_client.patch(
            f"/api/v1/usuarios/{auditor_equipe_a.id}",
            headers=headers_auditor,
            json={"role": "ADMIN"},
        ).status_code
        == 403
    )
    assert (
        api_client.get(
            f"/api/v1/usuarios/{auditor_externo.id}", headers=headers_auditor
        ).status_code
        == 403
    )
    assert (
        api_client.get(
            f"/api/v1/usuarios/{auditor_equipe_a.id}", headers=headers_auditor
        ).status_code
        == 200
    )

    # 2. MANAGER lista apenas a si mesmo e sua equipe; não acessa externo nem cria/edita contas
    lista_gerente = api_client.get("/api/v1/usuarios", headers=headers_gerente)
    assert lista_gerente.status_code == 200
    ids_visiveis = {item["id"] for item in lista_gerente.json()["items"]}
    assert ids_visiveis == {gerente_a.id, auditor_equipe_a.id}

    assert (
        api_client.get(
            f"/api/v1/usuarios/{auditor_equipe_a.id}", headers=headers_gerente
        ).status_code
        == 200
    )
    assert (
        api_client.get(
            f"/api/v1/usuarios/{auditor_externo.id}", headers=headers_gerente
        ).status_code
        == 403
    )
    assert (
        api_client.post(
            "/api/v1/usuarios", headers=headers_gerente, json=payload_valido_criacao
        ).status_code
        == 403
    )
    assert (
        api_client.patch(
            f"/api/v1/usuarios/{auditor_equipe_a.id}",
            headers=headers_gerente,
            json={"nome_completo": "Tentativa Gerente"},
        ).status_code
        == 403
    )

    # 3. ADMIN cria usuário, trata conflitos (409) e hierarquia inválida (422)
    resp_criado = api_client.post(
        "/api/v1/usuarios",
        headers=headers_admin,
        json=payload_valido_criacao,
    )
    assert resp_criado.status_code == 201
    novo_id = resp_criado.json()["id"]

    # Duplicidade de código ou username -> 409
    assert (
        api_client.post(
            "/api/v1/usuarios", headers=headers_admin, json=payload_valido_criacao
        ).status_code
        == 409
    )
    assert (
        api_client.post(
            "/api/v1/usuarios",
            headers=headers_admin,
            json={**payload_valido_criacao, "codigo": "AUD-400"},
        ).status_code
        == 409
    )

    # Gerente que é AUDITOR -> 422
    assert (
        api_client.post(
            "/api/v1/usuarios",
            headers=headers_admin,
            json={
                **payload_valido_criacao,
                "codigo": "AUD-401",
                "username": "auditor.401",
                "gerente_id": auditor_externo.id,
            },
        ).status_code
        == 422
    )

    # 4. Proteções de auto-desativação, auto-rebaixamento e último ADMIN ativo
    assert (
        api_client.patch(
            f"/api/v1/usuarios/{admin.id}",
            headers=headers_admin,
            json={"ativo": False},
        ).status_code
        == 422
    )
    assert (
        api_client.patch(
            f"/api/v1/usuarios/{admin.id}",
            headers=headers_admin,
            json={"role": "MANAGER"},
        ).status_code
        == 422
    )

    # Usuário não pode ser gerente de si mesmo -> 422 sem mutar nome_completo enviado junto
    resp_ciclo = api_client.patch(
        f"/api/v1/usuarios/{gerente_a.id}",
        headers=headers_admin,
        json={"nome_completo": "Nome Que Nao Deve Persistir", "gerente_id": gerente_a.id},
    )
    assert resp_ciclo.status_code == 422
    db_session.expire_all()
    assert db_session.get(Usuario, gerente_a.id).nome_completo == "Gerente Regional A"  # type: ignore[union-attr]

    # Atualização administrativa válida (gerente_id=null) e 404 para ID inexistente
    resp_update = api_client.patch(
        f"/api/v1/usuarios/{novo_id}",
        headers=headers_admin,
        json={
            "nome_completo": "Auditor Atualizado",
            "username": "novo.auditor.renomeado",
            "role": "ADMIN",
            "ativo": True,
            "gerente_id": None,
            "nova_senha": "NovaSenhaAdmin456",
        },
    )
    assert resp_update.status_code == 200
    assert resp_update.json()["gerente_id"] is None
    assert resp_update.json()["nome_completo"] == "Auditor Atualizado"
    assert resp_update.json()["role"] == "ADMIN"

    # Com dois ADMINs ativos, o primeiro ADMIN consegue desativar o segundo ADMIN
    resp_desativa_segundo_admin = api_client.patch(
        f"/api/v1/usuarios/{novo_id}",
        headers=headers_admin,
        json={"ativo": False},
    )
    assert resp_desativa_segundo_admin.status_code == 200
    assert resp_desativa_segundo_admin.json()["ativo"] is False

    # Filtros combinados (busca ILIKE escapada + role + ativo) na listagem de usuários
    resp_filtro = api_client.get(
        "/api/v1/usuarios",
        headers=headers_admin,
        params={"busca": "AUD-301", "role": "AUDITOR", "ativo": True},
    )
    assert resp_filtro.status_code == 200
    assert resp_filtro.json()["total"] == 1
    assert resp_filtro.json()["items"][0]["codigo"] == "AUD-301"

    assert api_client.get("/api/v1/usuarios/99999", headers=headers_admin).status_code == 404
    assert (
        api_client.patch(
            "/api/v1/usuarios/99999",
            headers=headers_admin,
            json={"ativo": False},
        ).status_code
        == 404
    )


def test_filiais_e_categorias_autorizacao_paginacao_e_busca_literal_segura(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    gerente = _criar_usuario_fixture(
        db_session,
        codigo="GER-500",
        username="gerente.cadastros",
        nome_completo="Gerente Cadastros",
        senha="SenhaGerente123",
        role=Role.MANAGER,
    )
    auditor = _criar_usuario_fixture(
        db_session,
        codigo="AUD-500",
        username="auditor.cadastros",
        nome_completo="Auditor Cadastros",
        senha="SenhaAuditor123",
        role=Role.AUDITOR,
    )

    headers_gerente = _headers_auth(gerente, test_settings)
    headers_auditor = _headers_auth(auditor, test_settings)

    lista_tipos = api_client.get("/api/v1/tipos-negocio", headers=headers_gerente)
    assert lista_tipos.status_code == 200
    tipo_negocio_id = lista_tipos.json()["items"][0]["id"]
    catalogo_resp = api_client.post(
        "/api/v1/catalogo-atividades-padrao",
        headers=headers_gerente,
        json={
            "tipo_negocio_id": tipo_negocio_id,
            "titulo": "Atividade base cadastro",
            "peso": "1.0",
        },
    )
    assert catalogo_resp.status_code == 201
    catalogo_id = catalogo_resp.json()["id"]
    payload_filial_base = {
        "tipo_negocio_id": tipo_negocio_id,
        "catalogo_padrao_ids": [catalogo_id],
    }

    # 1. AUDITOR com payload válido recebe 403 ao tentar criar/editar filial ou categoria
    assert (
        api_client.post(
            "/api/v1/filiais",
            headers=headers_auditor,
            json={
                "nome": "Filial Proibida",
                "cidade": "Curitiba",
                **payload_filial_base,
            },
        ).status_code
        == 403
    )
    assert (
        api_client.post(
            "/api/v1/categorias",
            headers=headers_auditor,
            json={"nome": "Categoria Proibida"},
        ).status_code
        == 403
    )

    # 2. MANAGER cria filiais e categorias, incluindo textos literais com SQLi, XSS e curingas
    f1 = api_client.post(
        "/api/v1/filiais",
        headers=headers_gerente,
        json={
            "nome": "Filial 100% Operacional",
            "cidade": "São José",
            **payload_filial_base,
        },
    )
    assert f1.status_code == 201
    filial_id = f1.json()["id"]

    f2 = api_client.post(
        "/api/v1/filiais",
        headers=headers_gerente,
        json={
            "nome": "Unidade ' OR 1=1 -- <script>alert(1)</script>",
            "cidade": "Polo_Sul",
            **payload_filial_base,
        },
    )
    assert f2.status_code == 201
    assert f2.json()["nome"] == "Unidade ' OR 1=1 -- <script>alert(1)</script>"

    # Duplicidade de nome -> 409
    assert (
        api_client.post(
            "/api/v1/filiais",
            headers=headers_gerente,
            json={
                "nome": "filial 100% operacional",
                "cidade": "Outra",
                **payload_filial_base,
            },
        ).status_code
        == 409
    )

    # Atualização de filial
    resp_patch_filial = api_client.patch(
        f"/api/v1/filiais/{filial_id}",
        headers=headers_gerente,
        json={"cidade": "Curitiba", "ativa": False},
    )
    assert resp_patch_filial.status_code == 200
    assert resp_patch_filial.json()["ativa"] is False

    # AUDITOR lê normalmente; size enorme é truncado em 100; '%' e '_' são escapados
    busca_percent = api_client.get(
        "/api/v1/filiais",
        headers=headers_auditor,
        params={"busca": "%", "size": 5000},
    )
    assert busca_percent.status_code == 200
    dados_percent = busca_percent.json()
    assert dados_percent["size"] == 100
    assert dados_percent["total"] == 1
    assert dados_percent["items"][0]["nome"] == "Filial 100% Operacional"

    busca_underscore = api_client.get(
        "/api/v1/filiais",
        headers=headers_auditor,
        params={"busca": "_Sul"},
    )
    assert busca_underscore.status_code == 200
    assert busca_underscore.json()["total"] == 1

    # Categorias: criação, conflito, edição e filtro ativa
    c1 = api_client.post(
        "/api/v1/categorias",
        headers=headers_gerente,
        json={"nome": "Prevenção de Perdas"},
    )
    assert c1.status_code == 201
    cat_id = c1.json()["id"]

    assert (
        api_client.post(
            "/api/v1/categorias",
            headers=headers_gerente,
            json={"nome": "prevenção de perdas"},
        ).status_code
        == 409
    )

    c_patch = api_client.patch(
        f"/api/v1/categorias/{cat_id}",
        headers=headers_gerente,
        json={"nome": "Prevenção e Estoque", "ativa": True},
    )
    assert c_patch.status_code == 200
    assert c_patch.json()["nome"] == "Prevenção e Estoque"

    lista_cat = api_client.get(
        "/api/v1/categorias",
        headers=headers_auditor,
        params={"busca": "Estoque", "ativa": True},
    )
    assert lista_cat.status_code == 200
    assert lista_cat.json()["total"] == 1


def test_ca01_delete_usuario_desativa_e_bloqueia_auto_desativacao(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    admin = _criar_usuario_fixture(
        db_session,
        codigo="ADM-501",
        username="admin.delete",
        nome_completo="Admin Delete",
        senha="SenhaForte123",
        role=Role.ADMIN,
    )
    gerente = _criar_usuario_fixture(
        db_session,
        codigo="MGR-501",
        username="gerente.delete",
        nome_completo="Gerente Delete",
        senha="SenhaForte123",
        role=Role.MANAGER,
    )
    auditor = _criar_usuario_fixture(
        db_session,
        codigo="AUD-501",
        username="auditor.delete",
        nome_completo="Auditor Delete",
        senha="SenhaForte123",
        role=Role.AUDITOR,
    )
    h_admin = _headers_auth(admin, test_settings)
    h_gerente = _headers_auth(gerente, test_settings)

    # MANAGER recebe 403 ao tentar DELETE em usuário
    assert api_client.delete(f"/api/v1/usuarios/{auditor.id}", headers=h_gerente).status_code == 403

    # ADMIN não pode desativar a si mesmo (422)
    resp_self = api_client.delete(f"/api/v1/usuarios/{admin.id}", headers=h_admin)
    assert resp_self.status_code == 422

    # ADMIN desativa colaborador com sucesso via DELETE (desativação lógica)
    resp_del = api_client.delete(f"/api/v1/usuarios/{auditor.id}", headers=h_admin)
    assert resp_del.status_code == 200
    assert resp_del.json()["ativo"] is False

    # Usuário inexistente -> 404
    assert api_client.delete("/api/v1/usuarios/999999", headers=h_admin).status_code == 404


def test_ca02_crud_rest_catalogo_get_detalhe_e_delete_desativacao(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    gerente = _criar_usuario_fixture(
        db_session,
        codigo="MGR-502",
        username="gerente.catalogo",
        nome_completo="Gerente Catálogo",
        senha="SenhaForte123",
        role=Role.MANAGER,
    )
    auditor = _criar_usuario_fixture(
        db_session,
        codigo="AUD-502",
        username="auditor.catalogo",
        nome_completo="Auditor Catálogo",
        senha="SenhaForte123",
        role=Role.AUDITOR,
    )
    h_gerente = _headers_auth(gerente, test_settings)
    h_auditor = _headers_auth(auditor, test_settings)

    tipo_resp = api_client.post(
        "/api/v1/tipos-negocio",
        headers=h_gerente,
        json={"codigo": "LOG", "nome": "Logística"},
    )
    assert tipo_resp.status_code == 201
    tipo_id = tipo_resp.json()["id"]

    criado_resp = api_client.post(
        "/api/v1/catalogo-atividades-padrao",
        headers=h_gerente,
        json={
            "tipo_negocio_id": tipo_id,
            "titulo": "Conferência de doca",
            "descricao": "Validar lacres dos caminhões",
            "peso": "2.5",
        },
    )
    assert criado_resp.status_code == 201
    cat_id = criado_resp.json()["id"]

    # GET unitário
    det_resp = api_client.get(
        f"/api/v1/catalogo-atividades-padrao/{cat_id}",
        headers=h_auditor,
    )
    assert det_resp.status_code == 200
    assert det_resp.json()["titulo"] == "Conferência de doca"
    assert (
        api_client.get("/api/v1/catalogo-atividades-padrao/999999", headers=h_auditor).status_code
        == 404
    )

    # AUDITOR recebe 403 no DELETE
    assert (
        api_client.delete(
            f"/api/v1/catalogo-atividades-padrao/{cat_id}",
            headers=h_auditor,
        ).status_code
        == 403
    )

    # MANAGER desativa via DELETE -> ativa: false
    del_resp = api_client.delete(
        f"/api/v1/catalogo-atividades-padrao/{cat_id}",
        headers=h_gerente,
    )
    assert del_resp.status_code == 200
    assert del_resp.json()["ativa"] is False


def test_ca03_crud_rest_filial_get_patch_pacote_e_delete_desativacao(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    gerente = _criar_usuario_fixture(
        db_session,
        codigo="MGR-503",
        username="gerente.filial.crud",
        nome_completo="Gerente Filial CRUD",
        senha="SenhaForte123",
        role=Role.MANAGER,
    )
    h_gerente = _headers_auth(gerente, test_settings)

    tipo_resp = api_client.post(
        "/api/v1/tipos-negocio",
        headers=h_gerente,
        json={"codigo": "FARMA", "nome": "Farmácia"},
    )
    assert tipo_resp.status_code == 201
    tipo_id = tipo_resp.json()["id"]

    at1 = api_client.post(
        "/api/v1/catalogo-atividades-padrao",
        headers=h_gerente,
        json={"tipo_negocio_id": tipo_id, "titulo": "Controle de psicotrópicos"},
    ).json()["id"]
    at2 = api_client.post(
        "/api/v1/catalogo-atividades-padrao",
        headers=h_gerente,
        json={"tipo_negocio_id": tipo_id, "titulo": "Temperatura de geladeira"},
    ).json()["id"]

    filial_resp = api_client.post(
        "/api/v1/filiais",
        headers=h_gerente,
        json={
            "nome": "Filial Centro Farma",
            "cidade": "Londrina",
            "tipo_negocio_id": tipo_id,
            "catalogo_padrao_ids": [at1],
        },
    )
    assert filial_resp.status_code == 201
    filial_id = filial_resp.json()["id"]
    assert filial_resp.json()["catalogo_padrao_ids"] == [at1]

    # GET unitário retorna catalogo_padrao_ids
    get_resp = api_client.get(f"/api/v1/filiais/{filial_id}", headers=h_gerente)
    assert get_resp.status_code == 200
    assert get_resp.json()["catalogo_padrao_ids"] == [at1]

    # PATCH atualiza pacote catalogo_padrao_ids para [at1, at2]
    patch_resp = api_client.patch(
        f"/api/v1/filiais/{filial_id}",
        headers=h_gerente,
        json={"nome": "Filial Centro Farma II", "catalogo_padrao_ids": [at1, at2]},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["catalogo_padrao_ids"] == [at1, at2]

    # DELETE desativa filial logicamente
    del_resp = api_client.delete(f"/api/v1/filiais/{filial_id}", headers=h_gerente)
    assert del_resp.status_code == 200
    assert del_resp.json()["ativa"] is False


def test_enriquecimento_siai_filial_e_usuario(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    admin = _criar_usuario_fixture(
        db_session,
        codigo="ADM-SIAI",
        username="admin.siai",
        nome_completo="Admin SIAI",
        senha="SenhaForte123",
        role=Role.ADMIN,
    )
    headers_admin = _headers_auth(admin, test_settings)

    tipo_resp = api_client.post(
        "/api/v1/tipos-negocio",
        headers=headers_admin,
        json={"codigo": "VAREJO", "nome": "Varejo Alimentar"},
    )
    assert tipo_resp.status_code == 201
    tipo_id = tipo_resp.json()["id"]

    at1 = api_client.post(
        "/api/v1/catalogo-atividades-padrao",
        headers=headers_admin,
        json={"tipo_negocio_id": tipo_id, "titulo": "Conferência de caixa"},
    ).json()["id"]
    at2 = api_client.post(
        "/api/v1/catalogo-atividades-padrao",
        headers=headers_admin,
        json={"tipo_negocio_id": tipo_id, "titulo": "Inventário rotativo"},
    ).json()["id"]

    # Rejeita UF inválida (422) e ausência de pacote de atividades (422)
    resp_uf_invalida = api_client.post(
        "/api/v1/filiais",
        headers=headers_admin,
        json={
            "nome": "Filial UF Inválida",
            "cidade": "Campinas",
            "uf": "SPX",
            "tipo_negocio_id": tipo_id,
            "catalogo_padrao_ids": [at1],
        },
    )
    assert resp_uf_invalida.status_code == 422

    resp_sem_pacote = api_client.post(
        "/api/v1/filiais",
        headers=headers_admin,
        json={
            "nome": "Filial Sem Pacote",
            "cidade": "Campinas",
            "tipo_negocio_id": tipo_id,
        },
    )
    assert resp_sem_pacote.status_code == 422

    # Criação de filial com campos SIAI e catalogo_itens (com item opcional)
    resp_filial = api_client.post(
        "/api/v1/filiais",
        headers=headers_admin,
        json={
            "nome": "Filial Campinas Norte",
            "cidade": "Campinas",
            "uf": " sp ",
            "gestor_nome": "  Carlos Eduardo  ",
            "gestor_tratamento": "Sr.",
            "centro_custo": "CC-1040",
            "tipo_negocio_id": tipo_id,
            "catalogo_itens": [
                {"catalogo_atividade_id": at1, "obrigatoria": True},
                {"catalogo_atividade_id": at2, "obrigatoria": False},
            ],
        },
    )
    assert resp_filial.status_code == 201
    dados_filial = resp_filial.json()
    filial_id = dados_filial["id"]
    assert dados_filial["uf"] == "SP"
    assert dados_filial["gestor_nome"] == "Carlos Eduardo"
    assert dados_filial["gestor_tratamento"] == "Sr."
    assert dados_filial["centro_custo"] == "CC-1040"
    assert dados_filial["catalogo_padrao_ids"] == [at1, at2]
    assert dados_filial["catalogo_itens"] == [
        {"catalogo_atividade_id": at1, "obrigatoria": True},
        {"catalogo_atividade_id": at2, "obrigatoria": False},
    ]

    # PATCH: rejeita UF inválida (422)
    assert (
        api_client.patch(
            f"/api/v1/filiais/{filial_id}",
            headers=headers_admin,
            json={"uf": "1A"},
        ).status_code
        == 422
    )

    # PATCH: atualiza campos SIAI, limpa campos opcionais vazios e atualiza catalogo_itens
    resp_patch_filial = api_client.patch(
        f"/api/v1/filiais/{filial_id}",
        headers=headers_admin,
        json={
            "uf": "",
            "gestor_nome": "Maria Fernanda",
            "gestor_tratamento": "",
            "centro_custo": None,
            "catalogo_itens": [
                {"catalogo_atividade_id": at1, "obrigatoria": False},
            ],
        },
    )
    assert resp_patch_filial.status_code == 200
    atualizada = resp_patch_filial.json()
    assert atualizada["uf"] is None
    assert atualizada["gestor_nome"] == "Maria Fernanda"
    assert atualizada["gestor_tratamento"] is None
    assert atualizada["centro_custo"] is None
    assert atualizada["catalogo_padrao_ids"] == [at1]
    assert atualizada["catalogo_itens"] == [
        {"catalogo_atividade_id": at1, "obrigatoria": False},
    ]

    # PATCH retrocompatível via catalogo_padrao_ids marca todos como obrigatoria=True
    resp_patch_legado = api_client.patch(
        f"/api/v1/filiais/{filial_id}",
        headers=headers_admin,
        json={"catalogo_padrao_ids": [at1, at2]},
    )
    assert resp_patch_legado.status_code == 200
    assert resp_patch_legado.json()["catalogo_itens"] == [
        {"catalogo_atividade_id": at1, "obrigatoria": True},
        {"catalogo_atividade_id": at2, "obrigatoria": True},
    ]

    # Criação e atualização de Usuário com cargo_funcional e data_admissao
    resp_user = api_client.post(
        "/api/v1/usuarios",
        headers=headers_admin,
        json={
            "codigo": "AUD-SIAI-1",
            "nome_completo": "Auditor Funcional SIAI",
            "username": "auditor.siai.1",
            "senha": "SenhaForte123",
            "role": "AUDITOR",
            "cargo_funcional": "  Auditor Pleno  ",
            "data_admissao": "2023-04-15",
        },
    )
    assert resp_user.status_code == 201
    dados_user = resp_user.json()
    user_id = dados_user["id"]
    assert dados_user["cargo_funcional"] == "Auditor Pleno"
    assert dados_user["data_admissao"] == "2023-04-15"

    # PATCH de Usuário atualizando e depois limpando cargo_funcional e data_admissao
    resp_user_patch = api_client.patch(
        f"/api/v1/usuarios/{user_id}",
        headers=headers_admin,
        json={
            "cargo_funcional": "Auditor Sênior",
            "data_admissao": "2022-01-10",
        },
    )
    assert resp_user_patch.status_code == 200
    assert resp_user_patch.json()["cargo_funcional"] == "Auditor Sênior"
    assert resp_user_patch.json()["data_admissao"] == "2022-01-10"

    resp_user_limpar = api_client.patch(
        f"/api/v1/usuarios/{user_id}",
        headers=headers_admin,
        json={
            "cargo_funcional": "   ",
            "data_admissao": None,
        },
    )
    assert resp_user_limpar.status_code == 200
    assert resp_user_limpar.json()["cargo_funcional"] is None
    assert resp_user_limpar.json()["data_admissao"] is None


def test_cli_seed_admin_idempotente_e_exige_variaveis_de_ambiente(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    with pytest.raises(RuntimeError, match="SGA_ADMIN_CODIGO"):
        executar_seed_admin(db_session, env={})

    env_valido = {
        "SGA_ADMIN_CODIGO": "adm-seed",
        "SGA_ADMIN_USERNAME": "admin.seed",
        "SGA_ADMIN_NOME": "Administrador Seed",
        "SGA_ADMIN_SENHA": "SenhaBootstrap123",
    }
    criado = executar_seed_admin(db_session, env=env_valido)
    assert criado.role == Role.ADMIN
    assert criado.codigo == "ADM-SEED"

    # Segunda chamada é idempotente e retorna o mesmo registro
    repetido = executar_seed_admin(db_session, env=env_valido)
    assert repetido.id == criado.id

    # Entrada CLI main(["seed-admin"]) contra banco temporário isolado
    cli_db = tmp_path / "cli_seed.sqlite3"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{cli_db}")
    monkeypatch.setenv("JWT_SECRET_KEY", "segredo_cli_seed_com_mais_de_32_caracteres_validos")
    for chave, valor in env_valido.items():
        monkeypatch.setenv(chave, valor)

    get_settings.cache_clear()
    get_engine.cache_clear()
    get_session_factory.cache_clear()
    try:
        Base.metadata.create_all(get_engine())
        assert cli_main(["seed-admin"]) == 0
    finally:
        get_engine().dispose()
        get_session_factory.cache_clear()
        get_engine.cache_clear()
        get_settings.cache_clear()


def test_perfil_senha_aplica_rate_limit_contra_forca_bruta(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    auditor = _criar_usuario_fixture(
        db_session,
        codigo="AUD-RL1",
        username="auditor.rl",
        nome_completo="Auditor Rate Limit",
        senha="SenhaInicial1",
        role=Role.AUDITOR,
    )
    headers = _headers_auth(auditor, test_settings)

    for _ in range(5):
        resp = api_client.patch(
            "/api/v1/perfil/senha",
            headers=headers,
            json={"senha_atual": "SenhaErrada999", "nova_senha": "NovaSenhaForte2"},
        )
        assert resp.status_code == 400

    bloqueado = api_client.patch(
        "/api/v1/perfil/senha",
        headers=headers,
        json={"senha_atual": "SenhaErrada999", "nova_senha": "NovaSenhaForte2"},
    )
    assert bloqueado.status_code == 429
    assert int(bloqueado.headers["Retry-After"]) >= 1


def test_jwt_valida_iss_aud_e_revoga_sessao_em_troca_de_senha_ou_role(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    admin = _criar_usuario_fixture(
        db_session,
        codigo="ADM-TV1",
        username="admin.tv",
        nome_completo="Admin Token Version",
        senha="SenhaAdmin123",
        role=Role.ADMIN,
    )
    auditor = _criar_usuario_fixture(
        db_session,
        codigo="AUD-TV1",
        username="auditor.tv",
        nome_completo="Auditor Token Version",
        senha="SenhaInicial1",
        role=Role.AUDITOR,
    )

    segredo = (
        test_settings.jwt_secret_value
        if hasattr(test_settings, "jwt_secret_value")
        else test_settings.jwt_secret_key.get_secret_value()
    )
    agora_ts = int(datetime.now(UTC).timestamp())
    for claims_invalidas in (
        {
            "sub": str(auditor.id),
            "role": "AUDITOR",
            "tv": 0,
            "iss": "outro-emissor",
            "aud": test_settings.jwt_audience,
            "iat": agora_ts,
            "exp": agora_ts + 600,
        },
        {
            "sub": str(auditor.id),
            "role": "AUDITOR",
            "tv": 0,
            "iss": test_settings.jwt_issuer,
            "aud": "outra-audiencia",
            "iat": agora_ts,
            "exp": agora_ts + 600,
        },
        {
            "sub": str(auditor.id),
            "role": "AUDITOR",
            "iss": test_settings.jwt_issuer,
            "aud": test_settings.jwt_audience,
            "iat": agora_ts,
            "exp": agora_ts + 600,
        },
        {
            "sub": str(auditor.id),
            "role": "AUDITOR",
            "tv": -1,
            "iss": test_settings.jwt_issuer,
            "aud": test_settings.jwt_audience,
            "iat": agora_ts,
            "exp": agora_ts + 600,
        },
        {
            "sub": str(auditor.id),
            "role": "AUDITOR",
            "tv": True,
            "iss": test_settings.jwt_issuer,
            "aud": test_settings.jwt_audience,
            "iat": agora_ts,
            "exp": agora_ts + 600,
        },
    ):
        tok = jwt.encode(claims_invalidas, segredo, algorithm="HS256")
        assert (
            api_client.get("/api/v1/perfil", headers={"Authorization": f"Bearer {tok}"}).status_code
            == 401
        )

    # Login inicial emite token v0 válido
    login_v0 = api_client.post(
        "/api/v1/auth/login",
        json={"identificador": "AUD-TV1", "senha": "SenhaInicial1"},
    )
    assert login_v0.status_code == 200
    headers_v0 = {"Authorization": f"Bearer {login_v0.json()['access_token']}"}
    assert api_client.get("/api/v1/perfil", headers=headers_v0).status_code == 200

    # Troca da própria senha revoga imediatamente o token anterior (v0 -> v1)
    assert (
        api_client.patch(
            "/api/v1/perfil/senha",
            headers=headers_v0,
            json={"senha_atual": "SenhaInicial1", "nova_senha": "NovaSenhaForte2"},
        ).status_code
        == 204
    )
    assert api_client.get("/api/v1/perfil", headers=headers_v0).status_code == 401

    # Novo login emite token v1 válido
    login_v1 = api_client.post(
        "/api/v1/auth/login",
        json={"identificador": "AUD-TV1", "senha": "NovaSenhaForte2"},
    )
    assert login_v1.status_code == 200
    headers_v1 = {"Authorization": f"Bearer {login_v1.json()['access_token']}"}
    assert api_client.get("/api/v1/perfil", headers=headers_v1).status_code == 200

    # Alteração de role pelo ADMIN também revoga o token v1 imediatamente
    headers_admin = _headers_auth(admin, test_settings)
    assert (
        api_client.patch(
            f"/api/v1/usuarios/{auditor.id}",
            headers=headers_admin,
            json={"role": "MANAGER"},
        ).status_code
        == 200
    )
    assert api_client.get("/api/v1/perfil", headers=headers_v1).status_code == 401

    # Redefinição de senha pelo ADMIN também revoga o token subsequente
    login_v2 = api_client.post(
        "/api/v1/auth/login",
        json={"identificador": "AUD-TV1", "senha": "NovaSenhaForte2"},
    )
    headers_v2 = {"Authorization": f"Bearer {login_v2.json()['access_token']}"}
    assert api_client.get("/api/v1/perfil", headers=headers_v2).status_code == 200

    assert (
        api_client.patch(
            f"/api/v1/usuarios/{auditor.id}",
            headers=headers_admin,
            json={"nova_senha": "SenhaResetAdmin3"},
        ).status_code
        == 200
    )
    assert api_client.get("/api/v1/perfil", headers=headers_v2).status_code == 401
