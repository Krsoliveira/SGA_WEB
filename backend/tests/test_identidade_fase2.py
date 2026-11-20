from decimal import Decimal
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.domain.enums import Role
from tests.test_auth_e_cadastros import _criar_usuario_fixture, _headers_auth


def test_tipos_negocio_catalogo_uuid_estavel_e_historico_peso(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    admin = _criar_usuario_fixture(
        db_session,
        codigo="ADM-120",
        username="admin.identidade",
        nome_completo="Admin Identidade",
        senha="SenhaAdmin123",
        role=Role.ADMIN,
    )
    auditor = _criar_usuario_fixture(
        db_session,
        codigo="AUD-120",
        username="auditor.identidade",
        nome_completo="Auditor Identidade",
        senha="SenhaAuditor123",
        role=Role.AUDITOR,
    )
    headers_admin = _headers_auth(admin, test_settings)
    headers_auditor = _headers_auth(auditor, test_settings)

    resp_tipo = api_client.post(
        "/api/v1/tipos-negocio",
        headers=headers_admin,
        json={"codigo": "adm", "nome": "Administrativo", "ativa": True},
    )
    assert resp_tipo.status_code == 201
    tipo = resp_tipo.json()
    assert tipo["codigo"] == "ADM"
    tipo_id = tipo["id"]

    assert (
        api_client.post(
            "/api/v1/tipos-negocio",
            headers=headers_auditor,
            json={"codigo": "LOG", "nome": "Logística"},
        ).status_code
        == 403
    )

    resp_cat = api_client.post(
        "/api/v1/catalogo-atividades-padrao",
        headers=headers_admin,
        json={
            "tipo_negocio_id": tipo_id,
            "titulo": "Conferência de estoque",
            "descricao": "Contagem cíclica",
            "peso": "1.0",
        },
    )
    assert resp_cat.status_code == 201
    catalogo = resp_cat.json()
    item_uuid = catalogo["uuid"]
    parsed = UUID(item_uuid)
    assert parsed.version == 7
    catalogo_id = catalogo["id"]

    resp_get = api_client.get(
        f"/api/v1/catalogo-atividades-padrao?tipo_negocio_id={tipo_id}",
        headers=headers_auditor,
    )
    assert resp_get.status_code == 200
    assert any(row["uuid"] == item_uuid for row in resp_get.json()["items"])

    resp_patch = api_client.patch(
        f"/api/v1/catalogo-atividades-padrao/{catalogo_id}",
        headers=headers_admin,
        json={"peso": "2.5"},
    )
    assert resp_patch.status_code == 200
    assert Decimal(resp_patch.json()["peso"]) == Decimal("2.5")
    assert resp_patch.json()["uuid"] == item_uuid

    historico = api_client.get(
        f"/api/v1/catalogo-atividades-padrao/{catalogo_id}/historico-peso",
        headers=headers_auditor,
    )
    assert historico.status_code == 200
    corpo_hist = historico.json()
    assert corpo_hist["total"] == 1
    assert Decimal(corpo_hist["items"][0]["peso_anterior"]) == Decimal("1.0")
    assert Decimal(corpo_hist["items"][0]["peso_novo"]) == Decimal("2.5")


def test_filial_exige_tipo_negocio_ativo(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    gerente = _criar_usuario_fixture(
        db_session,
        codigo="GER-120",
        username="gerente.filial.tipo",
        nome_completo="Gerente Filial Tipo",
        senha="SenhaGerente123",
        role=Role.MANAGER,
    )
    headers = _headers_auth(gerente, test_settings)

    resp_tipo = api_client.post(
        "/api/v1/tipos-negocio",
        headers=headers,
        json={"codigo": "LOG", "nome": "Logística", "ativa": True},
    )
    tipo_id = resp_tipo.json()["id"]

    cat = api_client.post(
        "/api/v1/catalogo-atividades-padrao",
        headers=headers,
        json={"tipo_negocio_id": tipo_id, "titulo": "Recebimento", "peso": "1.0"},
    )
    assert cat.status_code == 201

    resp_filial = api_client.post(
        "/api/v1/filiais",
        headers=headers,
        json={
            "nome": "CD Logística",
            "cidade": "Campinas",
            "tipo_negocio_id": tipo_id,
            "catalogo_padrao_ids": [cat.json()["id"]],
        },
    )
    assert resp_filial.status_code == 201
    assert resp_filial.json()["tipo_negocio_id"] == tipo_id

    api_client.patch(
        f"/api/v1/tipos-negocio/{tipo_id}",
        headers=headers,
        json={"ativa": False},
    )
    assert (
        api_client.post(
            "/api/v1/filiais",
            headers=headers,
            json={
                "nome": "CD Inativo",
                "cidade": "SP",
                "tipo_negocio_id": tipo_id,
                "catalogo_padrao_ids": [cat.json()["id"]],
            },
        ).status_code
        == 409
    )
