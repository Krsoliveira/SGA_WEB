from decimal import Decimal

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
    sincronizar_pacote_catalogo_filial,
)


def test_conclusao_persiste_nota_e_snapshot(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    gerente = criar_usuario(db_session, codigo="GER-N1", username="ger.n1", role=Role.MANAGER)
    auditor = criar_usuario(
        db_session,
        codigo="AUD-N1",
        username="aud.n1",
        role=Role.AUDITOR,
        gerente_id=gerente.id,
    )
    categoria = criar_categoria(db_session, "Caixa")
    tipo = garantir_tipo_negocio_geral(db_session)
    criar_catalogo_atividade(
        db_session,
        tipo_negocio=tipo,
        titulo="Item A",
        peso=Decimal("2.0"),
    )
    criar_catalogo_atividade(
        db_session,
        tipo_negocio=tipo,
        titulo="Item B",
        peso=Decimal("1.0"),
    )
    filial = criar_filial(db_session, "Matriz")
    sincronizar_pacote_catalogo_filial(db_session, filial)
    db_session.commit()
    h_auditor = headers_de(auditor, test_settings)
    h_gerente = headers_de(gerente, test_settings)
    auditoria = abrir_auditoria(api_client, h_auditor, categoria=categoria, filial=filial)
    base = f"/api/v1/auditorias/{auditoria['id']}"
    atividades = auditoria["atividades"]
    assert isinstance(atividades, list)
    assert len(atividades) == 2
    for atividade in atividades:
        api_client.patch(
            f"{base}/atividades/{atividade['id']}",
            headers=h_auditor,
            json={"situacao": "SEM_IRREGULARIDADES"},
        )
    assert api_client.post(f"{base}/submeter", headers=h_auditor).status_code == 200
    assert api_client.post(f"{base}/aprovar", headers=h_gerente).status_code == 200
    concluida = api_client.post(
        f"{base}/concluir",
        headers=h_auditor,
        json={"contexto_apresentacao": "Apresentação à diretoria."},
    )
    assert concluida.status_code == 200
    corpo = concluida.json()
    assert Decimal(str(corpo["nota_final"])) == Decimal("5.0")
    assert corpo["nota_calculo_detalhe"] is not None
    assert Decimal(corpo["nota_calculo_detalhe"]["soma_pesos"]) == Decimal("3")
    assert len(corpo["nota_calculo_detalhe"]["linhas"]) == 2
