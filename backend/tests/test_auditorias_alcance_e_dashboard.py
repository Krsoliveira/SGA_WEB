from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect as sa_inspect
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AcessoNegadoError, RecursoNaoEncontradoError
from app.domain.enums import Role
from app.services.auditorias.alcance import carregar_auditoria_resumo_no_alcance
from tests.helpers import (
    abrir_auditoria,
    avaliar_e_submeter,
    criar_catalogo_atividade,
    criar_categoria,
    criar_filial,
    criar_usuario,
    garantir_tipo_negocio_geral,
    headers_de,
)

STATUS_VALIDOS = ("EM_ELABORACAO", "PENDENTE_REVISAO", "APROVADO", "CONCLUIDO")


def test_alcance_por_objeto_listagem_e_kpis_do_dashboard_batem_com_a_lista(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    ano = datetime.now(UTC).year
    admin = criar_usuario(db_session, codigo="ADM-E1", username="adm.e1", role=Role.ADMIN)
    gerente = criar_usuario(db_session, codigo="GER-E1", username="ger.e1", role=Role.MANAGER)
    auditor_a = criar_usuario(
        db_session, codigo="AUD-E1", username="aud.e1", role=Role.AUDITOR, gerente_id=gerente.id
    )
    auditor_b = criar_usuario(db_session, codigo="AUD-E2", username="aud.e2", role=Role.AUDITOR)
    categoria = criar_categoria(db_session, "Caixa")
    filial = criar_filial(db_session, "Matriz")
    tipo_geral = garantir_tipo_negocio_geral(db_session)
    criar_catalogo_atividade(
        db_session,
        tipo_negocio=tipo_geral,
        titulo="Atividade base",
        descricao="Passo único",
    )
    h_a = headers_de(auditor_a, test_settings)
    h_b = headers_de(auditor_b, test_settings)
    h_gerente = headers_de(gerente, test_settings)
    h_admin = headers_de(admin, test_settings)

    a1 = abrir_auditoria(api_client, h_a, categoria=categoria, filial=filial)
    a2 = abrir_auditoria(api_client, h_a, categoria=categoria, filial=filial)
    avaliar_e_submeter(api_client, h_a, a2)
    b1 = abrir_auditoria(api_client, h_b, categoria=categoria, filial=filial)
    g1 = abrir_auditoria(api_client, h_gerente, categoria=categoria, filial=filial)

    # Anti-IDOR: o auditor B não lê nem altera nada do auditor A.
    url_a1 = f"/api/v1/auditorias/{a1['id']}"
    assert api_client.get(url_a1, headers=h_b).status_code == 403
    assert (
        api_client.patch(url_a1, headers=h_b, json={"data_final": "2026-06-01"}).status_code == 403
    )
    assert api_client.post(f"{url_a1}/submeter", headers=h_b).status_code == 403
    assert (
        api_client.post(
            f"{url_a1}/atividades", headers=h_b, json={"atividade_desc": "Invasão"}
        ).status_code
        == 403
    )
    assert api_client.get(f"{url_a1}/pdf", headers=h_b).status_code == 403
    assert api_client.get(url_a1, headers=h_gerente).status_code == 200
    assert api_client.get("/api/v1/auditorias/99999", headers=h_admin).status_code == 404

    def ids(headers: dict[str, str], **params: object) -> set[int]:
        resposta = api_client.get("/api/v1/auditorias", headers=headers, params=params)
        assert resposta.status_code == 200
        return {item["id"] for item in resposta.json()["items"]}

    assert ids(h_a) == {a1["id"], a2["id"]}
    assert ids(h_b) == {b1["id"]}
    assert ids(h_gerente) == {a1["id"], a2["id"], g1["id"]}
    assert ids(h_admin) == {a1["id"], a2["id"], b1["id"], g1["id"]}

    # Cada KPI do dashboard é exatamente a contagem da lista filtrada pelo mesmo status.
    for headers in (h_a, h_b, h_gerente, h_admin):
        resumo = api_client.get("/api/v1/dashboard/resumo", headers=headers).json()
        por_status = {
            "EM_ELABORACAO": resumo["em_elaboracao"],
            "PENDENTE_REVISAO": resumo["pendente_revisao"],
            "APROVADO": resumo["aprovado"],
            "CONCLUIDO": resumo["concluido"],
        }
        assert resumo["total"] == sum(por_status.values())
        assert resumo["total"] == len(ids(headers))
        for status, esperado in por_status.items():
            assert len(ids(headers, status=status)) == esperado
    assert api_client.get("/api/v1/dashboard/resumo", headers=h_admin).json()["total"] == 4

    # Busca literal, teto de página e ordenação explícita.
    assert ids(h_admin, busca="%") == set()
    assert ids(h_admin, busca="_") == set()
    assert ids(h_admin, busca=f"{ano}.0001") == {a1["id"]}
    grande = api_client.get("/api/v1/auditorias", headers=h_admin, params={"size": 5000})
    assert grande.json()["size"] == 100
    crescente = api_client.get(
        "/api/v1/auditorias",
        headers=h_admin,
        params={"ordenar_por": "codigo_relatorio", "direcao": "asc"},
    ).json()["items"]
    codigos = [item["codigo_relatorio"] for item in crescente]
    assert codigos == sorted(codigos)
    assert (
        api_client.get(
            "/api/v1/auditorias", headers=h_admin, params={"ordenar_por": "senha_hash"}
        ).status_code
        == 422
    )
    assert ids(h_admin, filial_id=filial.id, categoria_id=categoria.id) == ids(h_admin)
    assert ids(h_admin, realizado_por_id=auditor_b.id) == {b1["id"]}

    assert api_client.get("/api/v1/auditorias").status_code == 401
    assert api_client.get("/api/v1/dashboard/resumo").status_code == 401


def test_carregar_auditoria_resumo_no_alcance_respeita_anti_idor_e_nao_carrega_relacoes(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    admin = criar_usuario(db_session, codigo="ADM-R1", username="adm.r1", role=Role.ADMIN)
    gerente = criar_usuario(db_session, codigo="GER-R1", username="ger.r1", role=Role.MANAGER)
    auditor_a = criar_usuario(
        db_session, codigo="AUD-R1", username="aud.r1", role=Role.AUDITOR, gerente_id=gerente.id
    )
    auditor_b = criar_usuario(db_session, codigo="AUD-R2", username="aud.r2", role=Role.AUDITOR)
    categoria = criar_categoria(db_session, "Estoque")
    filial = criar_filial(db_session, "Filial Resumo")
    tipo_geral = garantir_tipo_negocio_geral(db_session)
    criar_catalogo_atividade(
        db_session,
        tipo_negocio=tipo_geral,
        titulo="Atividade resumo",
        descricao="Passo resumo",
    )
    auditoria_dados = abrir_auditoria(
        api_client, headers_de(auditor_a, test_settings), categoria=categoria, filial=filial
    )
    auditoria_id = auditoria_dados["id"]
    assert isinstance(auditoria_id, int)

    db_session.expire_all()
    resumo = carregar_auditoria_resumo_no_alcance(db_session, auditor_a, auditoria_id)
    assert resumo.id == auditoria_id
    unloaded = sa_inspect(resumo).unloaded
    assert {"atividades", "anexos", "vinculos_equipe", "categoria", "filial"}.issubset(unloaded)

    assert carregar_auditoria_resumo_no_alcance(db_session, gerente, auditoria_id).id == (
        auditoria_id
    )
    assert carregar_auditoria_resumo_no_alcance(db_session, admin, auditoria_id).id == auditoria_id

    with pytest.raises(AcessoNegadoError):
        carregar_auditoria_resumo_no_alcance(db_session, auditor_b, auditoria_id)

    with pytest.raises(RecursoNaoEncontradoError):
        carregar_auditoria_resumo_no_alcance(db_session, admin, 999999)
