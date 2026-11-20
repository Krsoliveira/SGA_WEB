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

PLANO = {
    "descricao_acoes": "Corrigir desvio identificado na visita anterior.",
    "prazo_alvo": "2026-12-31",
    "responsavel": "Gerente da unidade",
}


def _id_auditoria(payload: dict[str, object]) -> int:
    valor = payload["id"]
    assert isinstance(valor, int)
    return valor


def _concluir_relatorio(
    api_client: TestClient,
    *,
    h_auditor: dict[str, str],
    h_gerente: dict[str, str],
    auditoria_id: int,
    exige_plano: bool,
) -> None:
    base = f"/api/v1/auditorias/{auditoria_id}"
    if exige_plano:
        assert (
            api_client.put(f"{base}/plano-acao", headers=h_auditor, json=PLANO).status_code == 200
        )
    assert api_client.post(f"{base}/submeter", headers=h_auditor).status_code == 200
    assert api_client.post(f"{base}/aprovar", headers=h_gerente).status_code == 200
    conclusao = api_client.post(
        f"{base}/concluir",
        headers=h_auditor,
        json={"contexto_apresentacao": "Apresentação à diretoria."},
    )
    assert conclusao.status_code == 200, conclusao.text


def test_comparativo_visita_sem_relatorio_anterior(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    gerente = criar_usuario(db_session, codigo="GER-C0", username="ger.c0", role=Role.MANAGER)
    auditor = criar_usuario(
        db_session,
        codigo="AUD-C0",
        username="aud.c0",
        role=Role.AUDITOR,
        gerente_id=gerente.id,
    )
    categoria = criar_categoria(db_session, "Comparativo")
    filial = criar_filial(db_session, "Loja A")
    tipo = garantir_tipo_negocio_geral(db_session)
    criar_catalogo_atividade(db_session, tipo_negocio=tipo, titulo="Checagem", peso=Decimal("1.0"))
    h_auditor = headers_de(auditor, test_settings)
    auditoria = abrir_auditoria(api_client, h_auditor, categoria=categoria, filial=filial)
    resposta = api_client.get(
        f"/api/v1/auditorias/{auditoria['id']}/comparativo-visita",
        headers=h_auditor,
    )
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["auditoria_anterior_id"] is None
    assert len(corpo["itens"]) == 1
    assert corpo["itens"][0]["tipo"] == "nova_atividade"


def test_conclusao_aplica_penalidade_reincidencia_na_nota(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    gerente = criar_usuario(db_session, codigo="GER-C1", username="ger.c1", role=Role.MANAGER)
    auditor = criar_usuario(
        db_session,
        codigo="AUD-C1",
        username="aud.c1",
        role=Role.AUDITOR,
        gerente_id=gerente.id,
    )
    categoria = criar_categoria(db_session, "Reincidência")
    filial = criar_filial(db_session, "Loja B")
    tipo = garantir_tipo_negocio_geral(db_session)
    criar_catalogo_atividade(db_session, tipo_negocio=tipo, titulo="Controle", peso=Decimal("1.0"))
    h_auditor = headers_de(auditor, test_settings)
    h_gerente = headers_de(gerente, test_settings)

    primeira = abrir_auditoria(
        api_client, h_auditor, categoria=categoria, filial=filial, data_inicio="2026-01-10"
    )
    base1 = f"/api/v1/auditorias/{primeira['id']}"
    atividades1 = primeira["atividades"]
    assert isinstance(atividades1, list)
    assert len(atividades1) == 1
    assert (
        api_client.patch(
            f"{base1}/atividades/{atividades1[0]['id']}",
            headers=h_auditor,
            json={
                "situacao": "IRREGULARIDADE_GRAVE",
                "nao_conformidade": "Falha grave recorrente no processo.",
                "recomendacao": "Revisar procedimento e treinar equipe.",
            },
        ).status_code
        == 200
    )
    _concluir_relatorio(
        api_client,
        h_auditor=h_auditor,
        h_gerente=h_gerente,
        auditoria_id=_id_auditoria(primeira),
        exige_plano=True,
    )

    segunda = abrir_auditoria(
        api_client, h_auditor, categoria=categoria, filial=filial, data_inicio="2026-06-10"
    )
    base2 = f"/api/v1/auditorias/{segunda['id']}"
    atividades2 = segunda["atividades"]
    assert isinstance(atividades2, list)
    assert len(atividades2) == 1
    assert (
        api_client.patch(
            f"{base2}/atividades/{atividades2[0]['id']}",
            headers=h_auditor,
            json={
                "situacao": "IRREGULARIDADE_GRAVE",
                "nao_conformidade": "Persistência da falha grave.",
                "recomendacao": "Escalar plano corretivo.",
            },
        ).status_code
        == 200
    )

    comparativo = api_client.get(f"{base2}/comparativo-visita", headers=h_auditor)
    assert comparativo.status_code == 200
    item = comparativo.json()["itens"][0]
    assert item["tipo"] == "par"
    assert item["reincidencia"] is True

    _concluir_relatorio(
        api_client,
        h_auditor=h_auditor,
        h_gerente=h_gerente,
        auditoria_id=_id_auditoria(segunda),
        exige_plano=True,
    )
    detalhe = api_client.get(f"{base2}", headers=h_auditor).json()
    assert Decimal(str(detalhe["nota_final"])) == Decimal("0.0")
    linhas = detalhe["nota_calculo_detalhe"]["linhas"]
    assert linhas[0]["reincidencia"] is True
    assert Decimal(linhas[0]["penalidade_reincidencia"]) > Decimal("0")


def test_patch_nao_realizada_nesta_visita_fora_da_nota(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    gerente = criar_usuario(db_session, codigo="GER-C2", username="ger.c2", role=Role.MANAGER)
    auditor = criar_usuario(
        db_session,
        codigo="AUD-C2",
        username="aud.c2",
        role=Role.AUDITOR,
        gerente_id=gerente.id,
    )
    categoria = criar_categoria(db_session, "Lacuna")
    tipo = garantir_tipo_negocio_geral(db_session)
    criar_catalogo_atividade(db_session, tipo_negocio=tipo, titulo="Item X", peso=Decimal("1.0"))
    criar_catalogo_atividade(db_session, tipo_negocio=tipo, titulo="Item Y", peso=Decimal("1.0"))
    filial = criar_filial(db_session, "Loja C")
    sincronizar_pacote_catalogo_filial(db_session, filial)
    db_session.commit()
    h_auditor = headers_de(auditor, test_settings)
    h_gerente = headers_de(gerente, test_settings)
    auditoria = abrir_auditoria(api_client, h_auditor, categoria=categoria, filial=filial)
    base = f"/api/v1/auditorias/{auditoria['id']}"
    atividades = auditoria["atividades"]
    assert isinstance(atividades, list)
    assert len(atividades) == 2
    assert (
        api_client.patch(
            f"{base}/atividades/{atividades[0]['id']}",
            headers=h_auditor,
            json={"situacao": "SEM_IRREGULARIDADES", "nao_realizada_nesta_visita": True},
        ).status_code
        == 200
    )
    assert (
        api_client.patch(
            f"{base}/atividades/{atividades[1]['id']}",
            headers=h_auditor,
            json={"situacao": "SEM_IRREGULARIDADES"},
        ).status_code
        == 200
    )
    _concluir_relatorio(
        api_client,
        h_auditor=h_auditor,
        h_gerente=h_gerente,
        auditoria_id=_id_auditoria(auditoria),
        exige_plano=False,
    )
    detalhe = api_client.get(base, headers=h_auditor).json()
    assert Decimal(str(detalhe["nota_final"])) == Decimal("5.0")
    assert len(detalhe["nota_calculo_detalhe"]["linhas"]) == 1
