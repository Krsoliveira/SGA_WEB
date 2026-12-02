from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.domain.enums import Role
from tests.helpers import (
    abrir_auditoria,
    avaliar_e_submeter,
    criar_categoria,
    criar_filial,
    criar_usuario,
    headers_de,
)


def _primeira_atividade_id(auditoria: dict[str, object]) -> int:
    atividades = auditoria["atividades"]
    assert isinstance(atividades, list) and atividades
    primeira = atividades[0]
    assert isinstance(primeira, dict)
    atividade_id = primeira["id"]
    assert isinstance(atividade_id, int)
    return atividade_id


def test_pendencias_ciclo_completo_filtros_e_data_solucao_automatica(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    gerente = criar_usuario(db_session, codigo="GER-P1", username="ger.p1", role=Role.MANAGER)
    auditor = criar_usuario(
        db_session,
        codigo="AUD-P1",
        username="aud.p1",
        role=Role.AUDITOR,
        gerente_id=gerente.id,
    )
    categoria = criar_categoria(db_session, "Pendências SIAI")
    filial_a = criar_filial(db_session, "Filial Pendência A")
    filial_b = criar_filial(db_session, "Filial Pendência B")

    h_aud = headers_de(auditor, test_settings)
    h_ger = headers_de(gerente, test_settings)

    aud_a1 = abrir_auditoria(api_client, h_aud, categoria=categoria, filial=filial_a)
    aud_a2 = abrir_auditoria(api_client, h_aud, categoria=categoria, filial=filial_a)
    aud_b1 = abrir_auditoria(api_client, h_aud, categoria=categoria, filial=filial_b)
    ativ_a1 = _primeira_atividade_id(aud_a1)
    ativ_b1 = _primeira_atividade_id(aud_b1)

    # Atividade de outra auditoria -> 422
    ativ_errada = api_client.post(
        f"/api/v1/auditorias/{aud_a1['id']}/pendencias",
        headers=h_aud,
        json={
            "descricao": "Pendência com atividade de outra auditoria.",
            "atividade_origem_id": ativ_b1,
        },
    )
    assert ativ_errada.status_code == 422

    # Criação válida (filial derivada no servidor)
    criacao = api_client.post(
        f"/api/v1/auditorias/{aud_a1['id']}/pendencias",
        headers=h_aud,
        json={
            "descricao": "Falta conciliação mensal de caixa na filial.",
            "atividade_origem_id": ativ_a1,
            "reincidente": True,
        },
    )
    assert criacao.status_code == 201, criacao.text
    pend = criacao.json()
    pend_id = pend["id"]
    assert pend["filial_id"] == filial_a.id
    assert pend["filial_nome"] == filial_a.nome
    assert pend["auditoria_origem_id"] == aud_a1["id"]
    assert pend["auditoria_origem_codigo"] == aud_a1["codigo_relatorio"]
    assert pend["atividade_origem_id"] == ativ_a1
    assert pend["auditoria_solucao_id"] is None
    assert pend["auditoria_solucao_codigo"] is None
    assert pend["situacao"] == "ABERTA"
    assert pend["reincidente"] is True
    assert pend["data_solucao"] is None
    assert pend["criado_por_id"] == auditor.id
    assert pend["criado_por_nome"] == auditor.nome_completo

    # Listagem com filtros
    lista_filtrada = api_client.get(
        "/api/v1/pendencias",
        headers=h_ger,
        params={
            "filial_id": filial_a.id,
            "situacao": "ABERTA",
            "auditoria_origem_id": aud_a1["id"],
        },
    )
    assert lista_filtrada.status_code == 200, lista_filtrada.text
    assert lista_filtrada.json()["total"] == 1
    assert lista_filtrada.json()["items"][0]["id"] == pend_id

    # Auditoria de solução de outra filial -> 422
    sol_outra_filial = api_client.patch(
        f"/api/v1/pendencias/{pend_id}",
        headers=h_ger,
        json={"auditoria_solucao_id": aud_b1["id"]},
    )
    assert sol_outra_filial.status_code == 422

    # Atualização para EM_ANDAMENTO
    em_andamento = api_client.patch(
        f"/api/v1/pendencias/{pend_id}",
        headers=h_aud,
        json={
            "evolucao": "Gestor iniciou conciliação dos últimos 3 meses.",
            "situacao": "EM_ANDAMENTO",
            "reincidente": False,
        },
    )
    assert em_andamento.status_code == 200, em_andamento.text
    assert em_andamento.json()["situacao"] == "EM_ANDAMENTO"
    assert em_andamento.json()["reincidente"] is False
    assert em_andamento.json()["data_solucao"] is None

    # Atualização para SOLUCIONADA sem data_solucao -> preenche automaticamente com data UTC atual
    solucionada = api_client.patch(
        f"/api/v1/pendencias/{pend_id}",
        headers=h_ger,
        json={
            "situacao": "SOLUCIONADA",
            "auditoria_solucao_id": aud_a2["id"],
            "evolucao": "Conciliação regularizada e comprovada na visita seguinte.",
        },
    )
    assert solucionada.status_code == 200, solucionada.text
    dados_sol = solucionada.json()
    assert dados_sol["situacao"] == "SOLUCIONADA"
    assert dados_sol["data_solucao"] == datetime.now(UTC).date().isoformat()
    assert dados_sol["auditoria_solucao_id"] == aud_a2["id"]
    assert dados_sol["auditoria_solucao_codigo"] == aud_a2["codigo_relatorio"]

    # 404 para pendência inexistente
    assert (
        api_client.patch(
            "/api/v1/pendencias/999999",
            headers=h_ger,
            json={"situacao": "SOLUCIONADA"},
        ).status_code
        == 404
    )


def test_recuperacoes_validacao_exclusao_bloqueio_concluido_e_kpis_dashboard(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    admin = criar_usuario(db_session, codigo="ADM-R1", username="adm.r1", role=Role.ADMIN)
    gerente = criar_usuario(db_session, codigo="GER-R1", username="ger.r1", role=Role.MANAGER)
    auditor = criar_usuario(
        db_session,
        codigo="AUD-R1",
        username="aud.r1",
        role=Role.AUDITOR,
        gerente_id=gerente.id,
    )
    categoria = criar_categoria(db_session, "Recuperação Financeira")
    filial = criar_filial(db_session, "Filial Recuperação")

    h_adm = headers_de(admin, test_settings)
    h_ger = headers_de(gerente, test_settings)
    h_aud = headers_de(auditor, test_settings)

    aud1 = abrir_auditoria(api_client, h_aud, categoria=categoria, filial=filial)
    aud2 = abrir_auditoria(api_client, h_aud, categoria=categoria, filial=filial)
    ativ1 = _primeira_atividade_id(aud1)
    ativ2 = _primeira_atividade_id(aud2)

    # valor <= 0 -> 422
    for valor_invalido in ("0", "0.00", "-150.50"):
        resp = api_client.post(
            f"/api/v1/auditorias/{aud1['id']}/recuperacoes",
            headers=h_aud,
            json={
                "valor": valor_invalido,
                "data_recuperacao": "2026-05-15",
                "descricao": "Estorno de lançamento indevido.",
            },
        )
        assert resp.status_code == 422

    # atividade_id de outra auditoria -> 422
    resp_ativ = api_client.post(
        f"/api/v1/auditorias/{aud1['id']}/recuperacoes",
        headers=h_aud,
        json={
            "valor": "500.00",
            "data_recuperacao": "2026-05-15",
            "descricao": "Tentativa com atividade de outra auditoria.",
            "atividade_id": ativ2,
        },
    )
    assert resp_ativ.status_code == 422

    # Auditor cria recuperação 1 (R$ 1.250,50)
    r1 = api_client.post(
        f"/api/v1/auditorias/{aud1['id']}/recuperacoes",
        headers=h_aud,
        json={
            "valor": "1250.50",
            "data_recuperacao": "2026-05-15",
            "descricao": "Recuperação de cobrança duplicada de fornecedor.",
            "atividade_id": ativ1,
        },
    )
    assert r1.status_code == 201, r1.text
    rec1 = r1.json()
    assert rec1["filial_id"] == filial.id
    assert rec1["filial_nome"] == filial.nome
    assert rec1["auditoria_id"] == aud1["id"]
    assert rec1["auditoria_codigo"] == aud1["codigo_relatorio"]
    assert rec1["atividade_id"] == ativ1
    assert rec1["valor"] == "1250.50"
    assert rec1["registrado_por_id"] == auditor.id
    assert rec1["registrado_por_nome"] == auditor.nome_completo

    # Gerente cria recuperação 2 na mesma auditoria (R$ 749,50)
    r2 = api_client.post(
        f"/api/v1/auditorias/{aud1['id']}/recuperacoes",
        headers=h_ger,
        json={
            "valor": "749.50",
            "data_recuperacao": "2026-05-16",
            "descricao": "Ajuste de crédito tributário identificado.",
        },
    )
    assert r2.status_code == 201, r2.text
    rec2_id = r2.json()["id"]

    # Cria uma pendência aberta para validar KPIs no dashboard
    p1 = api_client.post(
        f"/api/v1/auditorias/{aud1['id']}/pendencias",
        headers=h_aud,
        json={"descricao": "Regularizar alvará de funcionamento."},
    )
    assert p1.status_code == 201
    p1_id = p1.json()["id"]

    # KPIs no dashboard refletem pendencias_abertas=1 e total_recuperado=2000.00
    resumo = api_client.get("/api/v1/dashboard/resumo", headers=h_aud).json()
    assert resumo["pendencias_abertas"] == 1
    assert resumo["total_recuperado"] == "2000.00"

    # Listagem de recuperações com filtros
    listagem = api_client.get(
        "/api/v1/recuperacoes",
        headers=h_ger,
        params={"filial_id": filial.id, "auditoria_id": aud1["id"]},
    )
    assert listagem.status_code == 200
    assert listagem.json()["total"] == 2

    # Auditor NÃO pode remover recuperação registrada pelo gerente (403)
    assert api_client.delete(f"/api/v1/recuperacoes/{rec2_id}", headers=h_aud).status_code == 403

    # Auditor PODE remover sua própria recuperação (204)
    assert api_client.delete(f"/api/v1/recuperacoes/{rec1['id']}", headers=h_aud).status_code == 204

    # 404 ao remover recuperação inexistente
    assert api_client.delete("/api/v1/recuperacoes/999999", headers=h_adm).status_code == 404

    # Solucionar pendência zera pendencias_abertas; total_recuperado fica 749.50
    api_client.patch(
        f"/api/v1/pendencias/{p1_id}",
        headers=h_ger,
        json={"situacao": "SOLUCIONADA"},
    )
    resumo_pos = api_client.get("/api/v1/dashboard/resumo", headers=h_ger).json()
    assert resumo_pos["pendencias_abertas"] == 0
    assert resumo_pos["total_recuperado"] == "749.50"

    # Submete, aprova e conclui auditoria -> remover recuperação restante retorna 409
    avaliar_e_submeter(api_client, h_aud, aud1)
    assert (
        api_client.post(f"/api/v1/auditorias/{aud1['id']}/aprovar", headers=h_adm).status_code
        == 200
    )
    assert (
        api_client.post(
            f"/api/v1/auditorias/{aud1['id']}/concluir",
            headers=h_adm,
            json={"contexto_apresentacao": "Encerrado em comitê."},
        ).status_code
        == 200
    )
    assert api_client.delete(f"/api/v1/recuperacoes/{rec2_id}", headers=h_adm).status_code == 409


def test_anti_idor_pendencias_recuperacoes_e_escopo_dashboard(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    admin = criar_usuario(db_session, codigo="ADM-I1", username="adm.i1", role=Role.ADMIN)
    gerente_a = criar_usuario(db_session, codigo="GER-I1", username="ger.i1", role=Role.MANAGER)
    gerente_b = criar_usuario(db_session, codigo="GER-I2", username="ger.i2", role=Role.MANAGER)
    auditor_a = criar_usuario(
        db_session,
        codigo="AUD-I1",
        username="aud.i1",
        role=Role.AUDITOR,
        gerente_id=gerente_a.id,
    )
    auditor_b = criar_usuario(
        db_session,
        codigo="AUD-I2",
        username="aud.i2",
        role=Role.AUDITOR,
        gerente_id=gerente_b.id,
    )
    categoria = criar_categoria(db_session, "Escopo SIAI")
    filial = criar_filial(db_session, "Filial Escopo")

    h_adm = headers_de(admin, test_settings)
    h_ger_a = headers_de(gerente_a, test_settings)
    h_ger_b = headers_de(gerente_b, test_settings)
    h_aud_a = headers_de(auditor_a, test_settings)
    h_aud_b = headers_de(auditor_b, test_settings)

    aud_a = abrir_auditoria(api_client, h_aud_a, categoria=categoria, filial=filial)

    pend = api_client.post(
        f"/api/v1/auditorias/{aud_a['id']}/pendencias",
        headers=h_aud_a,
        json={"descricao": "Pendência exclusiva da equipe A."},
    )
    assert pend.status_code == 201
    pend_id = pend.json()["id"]

    rec = api_client.post(
        f"/api/v1/auditorias/{aud_a['id']}/recuperacoes",
        headers=h_aud_a,
        json={
            "valor": "300.00",
            "data_recuperacao": "2026-05-20",
            "descricao": "Recuperação exclusiva da equipe A.",
        },
    )
    assert rec.status_code == 201
    rec_id = rec.json()["id"]

    # Auditor B e Gerente B não acessam nem alteram nada de A (403) e veem listas/KPIs zerados
    for h_ext in (h_aud_b, h_ger_b):
        assert (
            api_client.post(
                f"/api/v1/auditorias/{aud_a['id']}/pendencias",
                headers=h_ext,
                json={"descricao": "Tentativa indevida de pendência."},
            ).status_code
            == 403
        )
        assert (
            api_client.patch(
                f"/api/v1/pendencias/{pend_id}",
                headers=h_ext,
                json={"situacao": "SOLUCIONADA"},
            ).status_code
            == 403
        )
        assert (
            api_client.post(
                f"/api/v1/auditorias/{aud_a['id']}/recuperacoes",
                headers=h_ext,
                json={
                    "valor": "100.00",
                    "data_recuperacao": "2026-05-21",
                    "descricao": "Tentativa indevida de recuperação.",
                },
            ).status_code
            == 403
        )
        assert api_client.delete(f"/api/v1/recuperacoes/{rec_id}", headers=h_ext).status_code == 403
        assert api_client.get("/api/v1/pendencias", headers=h_ext).json()["total"] == 0
        assert api_client.get("/api/v1/recuperacoes", headers=h_ext).json()["total"] == 0
        resumo_ext = api_client.get("/api/v1/dashboard/resumo", headers=h_ext).json()
        assert resumo_ext["pendencias_abertas"] == 0
        assert resumo_ext["total_recuperado"] == "0.00"

    # Gerente A e Admin veem tudo no escopo
    for h_ok in (h_ger_a, h_adm):
        assert api_client.get("/api/v1/pendencias", headers=h_ok).json()["total"] == 1
        assert api_client.get("/api/v1/recuperacoes", headers=h_ok).json()["total"] == 1
        resumo_ok = api_client.get("/api/v1/dashboard/resumo", headers=h_ok).json()
        assert resumo_ok["pendencias_abertas"] == 1
        assert resumo_ok["total_recuperado"] == "300.00"
