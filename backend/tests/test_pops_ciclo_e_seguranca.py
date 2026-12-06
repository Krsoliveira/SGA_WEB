from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import criar_access_token, gerar_hash_senha
from app.domain.enums import Role, StatusAuditoria, StatusPOP, TipoBlocoPOP
from app.models.entities import (
    POP,
    AtividadeAuditoria,
    Auditoria,
    Categoria,
    TrilhaAuditoria,
    Usuario,
)
from app.repositories.cadastros_repo import proximo_codigo_categoria
from app.repositories.pops_repo import listar_pops_publicados_por_categoria
from tests.helpers import criar_filial


def _criar_usuario(
    session: Session,
    *,
    codigo: str,
    username: str,
    role: Role,
) -> Usuario:
    usuario = Usuario(
        codigo=codigo,
        username=username,
        nome_completo=f"Usuário {codigo}",
        senha_hash=gerar_hash_senha("SenhaSegura123"),
        role=role,
        ativo=True,
    )
    session.add(usuario)
    session.commit()
    session.refresh(usuario)
    return usuario


def _criar_categoria(session: Session, nome: str, *, ativa: bool = True) -> Categoria:
    cat = Categoria(codigo=proximo_codigo_categoria(session), nome=nome, ativa=ativa)
    session.add(cat)
    session.commit()
    session.refresh(cat)
    return cat


def _headers(usuario: Usuario, settings: Settings) -> dict[str, str]:
    token, _ = criar_access_token(
        usuario_id=usuario.id,
        role=usuario.role,
        token_version=usuario.token_version,
        settings=settings,
    )
    return {"Authorization": f"Bearer {token}"}


def test_ciclo_completo_pop_rascunho_revisao_devolucao_publicacao_e_arquivamento(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    gerente = _criar_usuario(
        db_session, codigo="GER-POP1", username="gerente.pop1", role=Role.MANAGER
    )
    auditor = _criar_usuario(
        db_session, codigo="AUD-POP1", username="auditor.pop1", role=Role.AUDITOR
    )
    cat_a = _criar_categoria(db_session, "Auditoria de Caixa")
    cat_b = _criar_categoria(db_session, "Auditoria Financeira")

    h_gerente = _headers(gerente, test_settings)
    h_auditor = _headers(auditor, test_settings)

    # 1. Auditor cria rascunho vazio; submissão sem passos é recusada (422) sem alterar status
    resp_criado = api_client.post(
        "/api/v1/pops",
        headers=h_auditor,
        json={"titulo": "Conferência de Fundo Fixo", "categoria_id": cat_a.id},
    )
    assert resp_criado.status_code == 201
    pop_id = resp_criado.json()["id"]
    assert resp_criado.json()["status"] == "RASCUNHO"
    assert resp_criado.json()["passos"] == []

    assert api_client.post(f"/api/v1/pops/{pop_id}/submeter", headers=h_auditor).status_code == 422

    # 2. Auditor substitui os blocos estruturados (ordem renumerada automaticamente 1..3)
    resp_passos = api_client.put(
        f"/api/v1/pops/{pop_id}/passos",
        headers=h_auditor,
        json={
            "passos": [
                {"tipo": TipoBlocoPOP.TITULO_SECAO, "conteudo": "1. Preparação"},
                {
                    "tipo": TipoBlocoPOP.TEXTO,
                    "conteudo": "Contar cédulas na presença do tesoureiro.",
                },
                {"tipo": TipoBlocoPOP.ALERTA, "conteudo": "Exigir assinatura imediata no termo."},
            ]
        },
    )
    assert resp_passos.status_code == 200
    ordens = [p["ordem"] for p in resp_passos.json()["passos"]]
    assert ordens == [1, 2, 3]

    # 3. Submete para revisão; qualquer tentativa de editar fora de RASCUNHO falha com 409
    resp_sub = api_client.post(f"/api/v1/pops/{pop_id}/submeter", headers=h_auditor)
    assert resp_sub.status_code == 200
    assert resp_sub.json()["status"] == "PENDENTE_REVISAO"

    assert (
        api_client.patch(
            f"/api/v1/pops/{pop_id}",
            headers=h_auditor,
            json={"titulo": "Tentativa Bloqueada"},
        ).status_code
        == 409
    )
    assert (
        api_client.put(
            f"/api/v1/pops/{pop_id}/passos",
            headers=h_auditor,
            json={"passos": [{"tipo": "TEXTO", "conteudo": "Tentativa Bloqueada"}]},
        ).status_code
        == 409
    )

    # 4. Gerente devolve para rascunho; auditor ajusta título/categoria e reenvia
    resp_dev = api_client.post(f"/api/v1/pops/{pop_id}/devolver", headers=h_gerente)
    assert resp_dev.status_code == 200
    assert resp_dev.json()["status"] == "RASCUNHO"

    resp_patch = api_client.patch(
        f"/api/v1/pops/{pop_id}",
        headers=h_auditor,
        json={"titulo": "Conferência de Fundo Fixo e Cofre", "categoria_id": cat_b.id},
    )
    assert resp_patch.status_code == 200
    assert resp_patch.json()["categoria_id"] == cat_b.id

    assert api_client.post(f"/api/v1/pops/{pop_id}/submeter", headers=h_auditor).status_code == 200

    # 5. Gerente publica; repositório de abertura de auditoria passa a encontrá-lo
    resp_pub = api_client.post(f"/api/v1/pops/{pop_id}/publicar", headers=h_gerente)
    assert resp_pub.status_code == 200
    assert resp_pub.json()["status"] == "PUBLICADO"

    publicados = listar_pops_publicados_por_categoria(db_session, cat_b.id)
    assert [p.id for p in publicados] == [pop_id]

    # 6. Gerente arquiva; deixa de sair para novas auditorias e bloqueia transições inválidas
    resp_arq = api_client.post(f"/api/v1/pops/{pop_id}/arquivar", headers=h_gerente)
    assert resp_arq.status_code == 200
    assert resp_arq.json()["status"] == "ARQUIVADO"

    assert listar_pops_publicados_por_categoria(db_session, cat_b.id) == []
    assert api_client.post(f"/api/v1/pops/{pop_id}/arquivar", headers=h_gerente).status_code == 409
    assert api_client.post(f"/api/v1/pops/{pop_id}/publicar", headers=h_gerente).status_code == 409
    assert api_client.post(f"/api/v1/pops/{pop_id}/devolver", headers=h_gerente).status_code == 409
    assert api_client.post(f"/api/v1/pops/{pop_id}/submeter", headers=h_gerente).status_code == 409

    acoes = list(
        db_session.scalars(
            select(TrilhaAuditoria.acao).where(TrilhaAuditoria.entidade == "POP")
        ).all()
    )
    assert "CRIAR_POP_RASCUNHO" in acoes
    assert "PUBLICAR_POP" in acoes
    assert "ARQUIVAR_POP" in acoes


def test_pops_alcance_por_autor_bloqueio_mass_assignment_e_403(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    gerente = _criar_usuario(
        db_session, codigo="GER-POP2", username="gerente.pop2", role=Role.MANAGER
    )
    auditor_a = _criar_usuario(
        db_session, codigo="AUD-POPA", username="auditor.popa", role=Role.AUDITOR
    )
    auditor_b = _criar_usuario(
        db_session, codigo="AUD-POPB", username="auditor.popb", role=Role.AUDITOR
    )
    cat = _criar_categoria(db_session, "Controles Internos")

    h_gerente = _headers(gerente, test_settings)
    h_a = _headers(auditor_a, test_settings)
    h_b = _headers(auditor_b, test_settings)

    # Sem token -> 401
    assert api_client.get("/api/v1/pops").status_code == 401

    # Auditor A cria rascunho; Gerente cria e publica outro POP
    rascunho_a = api_client.post(
        "/api/v1/pops",
        headers=h_a,
        json={
            "titulo": "Rascunho Privado de A",
            "categoria_id": cat.id,
            "passos": [{"tipo": "TEXTO", "conteudo": "Passo inicial"}],
        },
    ).json()
    pop_pub = api_client.post(
        "/api/v1/pops",
        headers=h_gerente,
        json={
            "titulo": "POP Público Corporativo",
            "categoria_id": cat.id,
            "passos": [{"tipo": "TEXTO", "conteudo": "Passo oficial"}],
        },
    ).json()
    assert (
        api_client.post(f"/api/v1/pops/{pop_pub['id']}/publicar", headers=h_gerente).status_code
        == 200
    )

    # Auditor B na listagem enxerga apenas o POP PUBLICADO (não enxerga o rascunho de A)
    lista_b = api_client.get("/api/v1/pops", headers=h_b).json()
    assert [item["id"] for item in lista_b["items"]] == [pop_pub["id"]]

    # Gerente enxerga ambos
    lista_g = api_client.get("/api/v1/pops", headers=h_gerente).json()
    assert {item["id"] for item in lista_g["items"]} == {rascunho_a["id"], pop_pub["id"]}

    # Anti-IDOR: Auditor B recebe 403 ao tentar acessar ou mutar rascunho de A
    rid = rascunho_a["id"]
    assert api_client.get(f"/api/v1/pops/{rid}", headers=h_b).status_code == 403
    assert (
        api_client.patch(f"/api/v1/pops/{rid}", headers=h_b, json={"titulo": "Invasao"}).status_code
        == 403
    )
    assert (
        api_client.put(
            f"/api/v1/pops/{rid}/passos",
            headers=h_b,
            json={"passos": [{"tipo": "TEXTO", "conteudo": "Invasao"}]},
        ).status_code
        == 403
    )
    assert api_client.post(f"/api/v1/pops/{rid}/submeter", headers=h_b).status_code == 403
    assert api_client.delete(f"/api/v1/pops/{rid}", headers=h_b).status_code == 403

    # Auditor A não pode publicar, devolver nem arquivar (403)
    assert api_client.post(f"/api/v1/pops/{rid}/publicar", headers=h_a).status_code == 403
    assert api_client.post(f"/api/v1/pops/{rid}/devolver", headers=h_a).status_code == 403
    assert api_client.post(f"/api/v1/pops/{pop_pub['id']}/arquivar", headers=h_a).status_code == 403

    # Mass assignment de status no PATCH -> 422 e POP segue RASCUNHO
    resp_mass = api_client.patch(
        f"/api/v1/pops/{rid}",
        headers=h_a,
        json={"titulo": "Novo Título", "status": "PUBLICADO"},
    )
    assert resp_mass.status_code == 422
    db_session.expire_all()
    pop_banco = db_session.get(POP, rid)
    assert pop_banco is not None
    assert pop_banco.status == StatusPOP.RASCUNHO
    assert pop_banco.titulo == "Rascunho Privado de A"


def test_exclusao_fisica_permitida_apenas_em_rascunho_sem_auditorias_vinculadas(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    gerente = _criar_usuario(
        db_session, codigo="GER-POP3", username="gerente.pop3", role=Role.MANAGER
    )
    cat = _criar_categoria(db_session, "Logística Reversa")
    filial = criar_filial(db_session, "CD Norte")

    h_gerente = _headers(gerente, test_settings)

    # 1. Rascunho órfão pode ser excluído fisicamente (204 -> 404)
    r_descartavel = api_client.post(
        "/api/v1/pops",
        headers=h_gerente,
        json={"titulo": "Rascunho Descartável", "categoria_id": cat.id},
    ).json()
    assert (
        api_client.delete(f"/api/v1/pops/{r_descartavel['id']}", headers=h_gerente).status_code
        == 204
    )
    assert (
        api_client.get(f"/api/v1/pops/{r_descartavel['id']}", headers=h_gerente).status_code == 404
    )

    # 2. POP referenciado por auditoria histórica bloqueia DELETE físico com 409
    r_vinculado = api_client.post(
        "/api/v1/pops",
        headers=h_gerente,
        json={
            "titulo": "POP Com Histórico",
            "categoria_id": cat.id,
            "passos": [{"tipo": "TEXTO", "conteudo": "Verificar nota fiscal."}],
        },
    ).json()

    auditoria = Auditoria(
        codigo_relatorio="2026.0001",
        ano_exercicio=2026,
        numero_sequencial=1,
        data_inicio=date(2026, 5, 10),
        status=StatusAuditoria.EM_ELABORACAO,
        categoria_id=cat.id,
        filial_id=filial.id,
        realizado_por_id=gerente.id,
        atividades=[
            AtividadeAuditoria(
                pop_origem_id=r_vinculado["id"],
                atividade_desc="POP Com Histórico",
            )
        ],
    )
    db_session.add(auditoria)
    db_session.commit()

    resp_del_vinculado = api_client.delete(
        f"/api/v1/pops/{r_vinculado['id']}",
        headers=h_gerente,
    )
    assert resp_del_vinculado.status_code == 409
    assert api_client.get(f"/api/v1/pops/{r_vinculado['id']}", headers=h_gerente).status_code == 200


def test_pops_armazenam_xss_sqli_literalmente_e_validam_categoria_ativa(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    gerente = _criar_usuario(
        db_session, codigo="GER-POP4", username="gerente.pop4", role=Role.MANAGER
    )
    cat_ativa = _criar_categoria(db_session, "TI e Segurança", ativa=True)
    cat_inativa = _criar_categoria(db_session, "Categoria Descontinuada", ativa=False)
    h_gerente = _headers(gerente, test_settings)

    # Categoria inexistente -> 404; categoria inativa -> 422
    assert (
        api_client.post(
            "/api/v1/pops",
            headers=h_gerente,
            json={"titulo": "POP Órfão", "categoria_id": 99999},
        ).status_code
        == 404
    )
    assert (
        api_client.post(
            "/api/v1/pops",
            headers=h_gerente,
            json={"titulo": "POP Categoria Inativa", "categoria_id": cat_inativa.id},
        ).status_code
        == 422
    )

    # Payloads XSS, SQLi e curingas '%'/'_' são persistidos e devolvidos literalmente
    titulo_literal = "POP 100% Crítico ' OR 1=1 --"
    conteudo_xss = "<img src=x onerror=alert('xss')> <script>window.pwn=1</script>"
    criado = api_client.post(
        "/api/v1/pops",
        headers=h_gerente,
        json={
            "titulo": titulo_literal,
            "categoria_id": cat_ativa.id,
            "passos": [{"tipo": "ALERTA", "conteudo": conteudo_xss}],
        },
    )
    assert criado.status_code == 201
    pop_id = criado.json()["id"]
    assert criado.json()["titulo"] == titulo_literal
    assert criado.json()["passos"][0]["conteudo"] == conteudo_xss

    # Busca com curinga '%' escapado e filtro status/categoria_id
    _ = api_client.post(
        "/api/v1/pops",
        headers=h_gerente,
        json={"titulo": "POP Sem Simbolo Percentual", "categoria_id": cat_ativa.id},
    )
    busca = api_client.get(
        "/api/v1/pops",
        headers=h_gerente,
        params={"busca": "%", "categoria_id": cat_ativa.id, "status": "RASCUNHO"},
    )
    assert busca.status_code == 200
    assert busca.json()["total"] == 1
    assert busca.json()["items"][0]["id"] == pop_id

    # Se a categoria for inativada antes da publicação ou não houver passos, publicação recusa (422)
    pop_sem_passos = api_client.post(
        "/api/v1/pops",
        headers=h_gerente,
        json={"titulo": "POP Vazio Para Publicar", "categoria_id": cat_ativa.id},
    ).json()
    assert (
        api_client.post(
            f"/api/v1/pops/{pop_sem_passos['id']}/publicar", headers=h_gerente
        ).status_code
        == 422
    )

    cat_ativa.ativa = False
    db_session.commit()
    assert api_client.post(f"/api/v1/pops/{pop_id}/publicar", headers=h_gerente).status_code == 422
