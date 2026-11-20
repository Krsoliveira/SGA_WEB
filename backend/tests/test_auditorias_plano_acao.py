from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.domain.enums import Role
from tests.helpers import (
    abrir_auditoria,
    criar_catalogo_atividade,
    criar_categoria,
    criar_filial,
    criar_usuario,
    garantir_tipo_negocio_geral,
    headers_de,
)


def test_submeter_bloqueia_sem_plano_quando_ha_irregularidade(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    auditor = criar_usuario(db_session, codigo="AUD-P1", username="aud.p1", role=Role.AUDITOR)
    categoria = criar_categoria(db_session, "Caixa")
    filial = criar_filial(db_session, "Matriz")
    tipo_geral = garantir_tipo_negocio_geral(db_session)
    criar_catalogo_atividade(db_session, tipo_negocio=tipo_geral, titulo="Checagem")
    headers = headers_de(auditor, test_settings)
    auditoria = abrir_auditoria(api_client, headers, categoria=categoria, filial=filial)
    base = f"/api/v1/auditorias/{auditoria['id']}"
    atividades = auditoria["atividades"]
    assert isinstance(atividades, list)
    atividade_id = atividades[0]["id"]
    api_client.patch(
        f"{base}/atividades/{atividade_id}",
        headers=headers,
        json={
            "situacao": "IRREGULARIDADE_LEVE",
            "nao_conformidade": "Desvio",
            "recomendacao": "Corrigir",
        },
    )
    submissao = api_client.post(f"{base}/submeter", headers=headers)
    assert submissao.status_code == 422
    assert "plano de ação" in submissao.json()["detail"].lower()

    plano = api_client.put(
        f"{base}/plano-acao",
        headers=headers,
        json={
            "descricao_acoes": "Executar reconciliação diária",
            "prazo_alvo": "2026-12-15",
            "responsavel": "Supervisor da loja",
        },
    )
    assert plano.status_code == 200
    assert plano.json()["plano_acao"]["exigido"] is True
    assert api_client.post(f"{base}/submeter", headers=headers).status_code == 200


def test_plano_acao_editavel_apenas_em_elaboracao(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    gerente = criar_usuario(db_session, codigo="GER-P2", username="ger.p2", role=Role.MANAGER)
    auditor = criar_usuario(
        db_session,
        codigo="AUD-P2",
        username="aud.p2",
        role=Role.AUDITOR,
        gerente_id=gerente.id,
    )
    categoria = criar_categoria(db_session, "Caixa")
    filial = criar_filial(db_session, "Matriz")
    tipo_geral = garantir_tipo_negocio_geral(db_session)
    criar_catalogo_atividade(db_session, tipo_negocio=tipo_geral, titulo="Item")
    h_auditor = headers_de(auditor, test_settings)
    h_gerente = headers_de(gerente, test_settings)
    auditoria = abrir_auditoria(api_client, h_auditor, categoria=categoria, filial=filial)
    base = f"/api/v1/auditorias/{auditoria['id']}"
    atividades = auditoria["atividades"]
    assert isinstance(atividades, list)
    atividade_id = atividades[0]["id"]
    api_client.patch(
        f"{base}/atividades/{atividade_id}",
        headers=h_auditor,
        json={"situacao": "SEM_IRREGULARIDADES"},
    )
    assert api_client.post(f"{base}/submeter", headers=h_auditor).status_code == 200
    corpo = {
        "descricao_acoes": "x",
        "prazo_alvo": "2026-12-01",
        "responsavel": "y",
    }
    assert api_client.put(f"{base}/plano-acao", headers=h_auditor, json=corpo).status_code == 409
    assert api_client.post(f"{base}/aprovar", headers=h_gerente).status_code == 200
    assert api_client.put(f"{base}/plano-acao", headers=h_auditor, json=corpo).status_code == 409
