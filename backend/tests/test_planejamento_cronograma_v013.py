from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.domain.calendario import (
    calcular_dias_uteis,
    calcular_percentual_execucao,
    trimestre_da_data,
)
from app.domain.enums import Role
from tests.helpers import (
    abrir_auditoria,
    avaliar_e_submeter,
    criar_categoria,
    criar_filial,
    criar_usuario,
    headers_de,
)


def test_dominio_calendario_puro() -> None:
    # Segunda (2026-06-01) a sexta (2026-06-05) -> 5 dias úteis
    assert calcular_dias_uteis(date(2026, 6, 1), date(2026, 6, 5)) == 5
    # Sexta (2026-06-05) a segunda (2026-06-08) -> 2 dias úteis (ignora sáb/dom)
    assert calcular_dias_uteis(date(2026, 6, 5), date(2026, 6, 8)) == 2
    # Sábado e domingo -> 0 dias úteis
    assert calcular_dias_uteis(date(2026, 6, 6), date(2026, 6, 7)) == 0
    # Mesmo dia útil -> 1
    assert calcular_dias_uteis(date(2026, 6, 3), date(2026, 6, 3)) == 1
    with pytest.raises(ValueError, match="data final"):
        calcular_dias_uteis(date(2026, 6, 5), date(2026, 6, 4))

    assert trimestre_da_data(date(2026, 1, 1)) == 1
    assert trimestre_da_data(date(2026, 3, 31)) == 1
    assert trimestre_da_data(date(2026, 4, 1)) == 2
    assert trimestre_da_data(date(2026, 6, 30)) == 2
    assert trimestre_da_data(date(2026, 7, 1)) == 3
    assert trimestre_da_data(date(2026, 9, 30)) == 3
    assert trimestre_da_data(date(2026, 10, 1)) == 4
    assert trimestre_da_data(date(2026, 12, 31)) == 4

    assert calcular_percentual_execucao(0, 5) == Decimal("0.0")
    assert calcular_percentual_execucao(-2, 1) == Decimal("0.0")
    assert calcular_percentual_execucao(4, 0) == Decimal("0.0")
    assert calcular_percentual_execucao(3, 1) == Decimal("33.3")
    assert calcular_percentual_execucao(2, 3) == Decimal("150.0")


def test_planejamento_anual_upsert_e_matriz_com_auditorias_por_trimestre(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    admin = criar_usuario(db_session, codigo="ADM-PL1", username="adm.pl1", role=Role.ADMIN)
    gerente = criar_usuario(db_session, codigo="GER-PL1", username="ger.pl1", role=Role.MANAGER)
    auditor = criar_usuario(
        db_session,
        codigo="AUD-PL1",
        username="aud.pl1",
        role=Role.AUDITOR,
        gerente_id=gerente.id,
    )
    categoria = criar_categoria(db_session, "Planejamento Anual")
    filial_a = criar_filial(db_session, "Filial Plan A")
    filial_b = criar_filial(db_session, "Filial Plan B")
    criar_filial(db_session, "Filial Plan Inativa", ativa=False)

    h_adm = headers_de(admin, test_settings)
    h_ger = headers_de(gerente, test_settings)
    h_aud = headers_de(auditor, test_settings)

    # Auditor não pode definir meta anual (403)
    resp_403 = api_client.put(
        f"/api/v1/planejamento-anual/2026/filiais/{filial_a.id}",
        headers=h_aud,
        json={
            "t1_planejado": 1,
            "t2_planejado": 1,
            "t3_planejado": 1,
            "t4_planejado": 1,
        },
    )
    assert resp_403.status_code == 403

    # Filial inexistente -> 404
    resp_404 = api_client.put(
        "/api/v1/planejamento-anual/2026/filiais/999999",
        headers=h_ger,
        json={
            "t1_planejado": 1,
            "t2_planejado": 0,
            "t3_planejado": 0,
            "t4_planejado": 0,
        },
    )
    assert resp_404.status_code == 404

    # Auditoria em T1 (APROVADO) e T2 (CONCLUIDO) na filial A; T3 em elaboração não deve contar
    aud_t1 = abrir_auditoria(
        api_client, h_aud, categoria=categoria, filial=filial_a, data_inicio="2026-02-10"
    )
    avaliar_e_submeter(api_client, h_aud, aud_t1)
    assert (
        api_client.post(f"/api/v1/auditorias/{aud_t1['id']}/aprovar", headers=h_ger).status_code
        == 200
    )

    aud_t2 = abrir_auditoria(
        api_client, h_aud, categoria=categoria, filial=filial_a, data_inicio="2026-05-15"
    )
    avaliar_e_submeter(api_client, h_aud, aud_t2)
    assert (
        api_client.post(f"/api/v1/auditorias/{aud_t2['id']}/aprovar", headers=h_ger).status_code
        == 200
    )
    assert (
        api_client.post(
            f"/api/v1/auditorias/{aud_t2['id']}/concluir",
            headers=h_ger,
            json={"contexto_apresentacao": "Concluída em comitê trimestral."},
        ).status_code
        == 200
    )

    # Em elaboração em T3 -> não conta como realizada
    abrir_auditoria(
        api_client, h_aud, categoria=categoria, filial=filial_a, data_inicio="2026-08-20"
    )

    # PUT cria meta da filial A e depois faz upsert atualizando
    put_1 = api_client.put(
        f"/api/v1/planejamento-anual/2026/filiais/{filial_a.id}",
        headers=h_ger,
        json={
            "t1_planejado": 1,
            "t2_planejado": 1,
            "t3_planejado": 0,
            "t4_planejado": 0,
            "observacao": "Meta inicial",
        },
    )
    assert put_1.status_code == 200, put_1.text
    assert put_1.json()["total_planejado"] == 2
    assert put_1.json()["total_realizado"] == 2
    assert put_1.json()["percentual_execucao"] == "100.0"

    put_2 = api_client.put(
        f"/api/v1/planejamento-anual/2026/filiais/{filial_a.id}",
        headers=h_adm,
        json={
            "t1_planejado": 1,
            "t2_planejado": 1,
            "t3_planejado": 1,
            "t4_planejado": 1,
            "observacao": "Meta revisada para 4 trimestres",
        },
    )
    assert put_2.status_code == 200, put_2.text
    assert put_2.json()["total_planejado"] == 4
    assert put_2.json()["total_realizado"] == 2
    assert put_2.json()["percentual_execucao"] == "50.0"
    assert put_2.json()["observacao"] == "Meta revisada para 4 trimestres"

    # GET matriz acessível por AUDITOR, retorna apenas filiais ativas ordenadas por código
    matriz_resp = api_client.get(
        "/api/v1/planejamento-anual",
        headers=h_aud,
        params={"ano": 2026},
    )
    assert matriz_resp.status_code == 200, matriz_resp.text
    matriz = matriz_resp.json()
    assert matriz["ano"] == 2026
    assert matriz["total_planejado"] == 4
    assert matriz["total_realizado"] == 2
    assert matriz["percentual_execucao"] == "50.0"
    assert len(matriz["itens"]) == 2
    assert [item["filial_id"] for item in matriz["itens"]] == [filial_a.id, filial_b.id]

    linha_a = matriz["itens"][0]
    assert linha_a["t1_realizado"] == 1
    assert linha_a["t2_realizado"] == 1
    assert linha_a["t3_realizado"] == 0
    assert linha_a["t4_realizado"] == 0
    assert linha_a["percentual_execucao"] == "50.0"

    linha_b = matriz["itens"][1]
    assert linha_b["total_planejado"] == 0
    assert linha_b["total_realizado"] == 0
    assert linha_b["percentual_execucao"] == "0.0"


def test_cronograma_crud_dias_uteis_validacoes_e_bloqueios(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    admin = criar_usuario(db_session, codigo="ADM-CR1", username="adm.cr1", role=Role.ADMIN)
    gerente = criar_usuario(db_session, codigo="GER-CR1", username="ger.cr1", role=Role.MANAGER)
    auditor = criar_usuario(
        db_session,
        codigo="AUD-CR1",
        username="aud.cr1",
        role=Role.AUDITOR,
        gerente_id=gerente.id,
    )
    auditor_inativo = criar_usuario(
        db_session,
        codigo="AUD-CR2",
        username="aud.cr2",
        role=Role.AUDITOR,
        ativo=False,
    )
    categoria = criar_categoria(db_session, "Cronograma Visitas")
    filial_a = criar_filial(db_session, "Filial Cron A")
    filial_b = criar_filial(db_session, "Filial Cron B")

    h_adm = headers_de(admin, test_settings)
    h_ger = headers_de(gerente, test_settings)
    h_aud = headers_de(auditor, test_settings)

    aud_a = abrir_auditoria(
        api_client, h_aud, categoria=categoria, filial=filial_a, data_inicio="2026-06-01"
    )
    aud_b = abrir_auditoria(
        api_client, h_aud, categoria=categoria, filial=filial_b, data_inicio="2026-06-01"
    )

    # AUDITOR não pode criar visita (403)
    assert (
        api_client.post(
            "/api/v1/cronograma",
            headers=h_aud,
            json={
                "filial_id": filial_a.id,
                "data_inicio_prevista": "2026-06-01",
                "data_fim_prevista": "2026-06-05",
            },
        ).status_code
        == 403
    )

    # Datas invertidas -> 422
    assert (
        api_client.post(
            "/api/v1/cronograma",
            headers=h_ger,
            json={
                "filial_id": filial_a.id,
                "data_inicio_prevista": "2026-06-10",
                "data_fim_prevista": "2026-06-05",
            },
        ).status_code
        == 422
    )

    # Ano fora da faixa -> 422
    assert (
        api_client.post(
            "/api/v1/cronograma",
            headers=h_ger,
            json={
                "filial_id": filial_a.id,
                "data_inicio_prevista": "2019-06-01",
                "data_fim_prevista": "2019-06-05",
            },
        ).status_code
        == 422
    )

    # Filial inexistente -> 404
    assert (
        api_client.post(
            "/api/v1/cronograma",
            headers=h_ger,
            json={
                "filial_id": 999999,
                "data_inicio_prevista": "2026-06-01",
                "data_fim_prevista": "2026-06-05",
            },
        ).status_code
        == 404
    )

    # Auditor líder inativo -> 422
    assert (
        api_client.post(
            "/api/v1/cronograma",
            headers=h_ger,
            json={
                "filial_id": filial_a.id,
                "auditor_lider_id": auditor_inativo.id,
                "data_inicio_prevista": "2026-06-01",
                "data_fim_prevista": "2026-06-05",
            },
        ).status_code
        == 422
    )

    # Auditoria de outra filial -> 422
    assert (
        api_client.post(
            "/api/v1/cronograma",
            headers=h_ger,
            json={
                "filial_id": filial_a.id,
                "auditoria_id": aud_b["id"],
                "data_inicio_prevista": "2026-06-01",
                "data_fim_prevista": "2026-06-05",
            },
        ).status_code
        == 422
    )

    # Criação válida com cálculo automático de dias úteis (seg 01/06 a sex 05/06 -> 5)
    c1 = api_client.post(
        "/api/v1/cronograma",
        headers=h_ger,
        json={
            "filial_id": filial_a.id,
            "auditor_lider_id": auditor.id,
            "auditoria_id": aud_a["id"],
            "data_inicio_prevista": "2026-06-01",
            "data_fim_prevista": "2026-06-05",
            "observacao": "Visita de rotina T2",
        },
    )
    assert c1.status_code == 201, c1.text
    v1 = c1.json()
    v1_id = v1["id"]
    assert v1["ano"] == 2026
    assert v1["trimestre"] == 2
    assert v1["filial_nome"] == filial_a.nome
    assert v1["auditor_lider_nome"] == auditor.nome_completo
    assert v1["auditoria_codigo"] == aud_a["codigo_relatorio"]
    assert v1["dias_uteis_previstos"] == 5
    assert v1["situacao"] == "PLANEJADA"

    # Criação em fim de semana garante mínimo de 1 dia útil
    c2 = api_client.post(
        "/api/v1/cronograma",
        headers=h_adm,
        json={
            "filial_id": filial_b.id,
            "data_inicio_prevista": "2026-06-06",
            "data_fim_prevista": "2026-06-07",
        },
    )
    assert c2.status_code == 201, c2.text
    v2_id = c2.json()["id"]
    assert c2.json()["dias_uteis_previstos"] == 1

    # Listagem com filtros acessível a AUDITOR
    listagem = api_client.get(
        "/api/v1/cronograma",
        headers=h_aud,
        params={"ano": 2026, "trimestre": 2, "filial_id": filial_a.id, "situacao": "PLANEJADA"},
    )
    assert listagem.status_code == 200, listagem.text
    assert listagem.json()["total"] == 1
    assert listagem.json()["items"][0]["id"] == v1_id

    # AUDITOR não pode atualizar nem remover (403)
    assert (
        api_client.patch(
            f"/api/v1/cronograma/{v1_id}",
            headers=h_aud,
            json={"situacao": "EM_EXECUCAO"},
        ).status_code
        == 403
    )
    assert api_client.delete(f"/api/v1/cronograma/{v1_id}", headers=h_aud).status_code == 403

    # PATCH valida datas invertidas, ano fora da faixa e auditoria de outra filial (422)
    assert (
        api_client.patch(
            f"/api/v1/cronograma/{v1_id}",
            headers=h_ger,
            json={"data_fim_prevista": "2026-05-31"},
        ).status_code
        == 422
    )
    assert (
        api_client.patch(
            f"/api/v1/cronograma/{v1_id}",
            headers=h_ger,
            json={"data_inicio_prevista": "2019-01-01", "data_fim_prevista": "2019-01-02"},
        ).status_code
        == 422
    )
    assert (
        api_client.patch(
            f"/api/v1/cronograma/{v1_id}",
            headers=h_ger,
            json={"data_inicio_realizada": "2026-06-10", "data_fim_realizada": "2026-06-08"},
        ).status_code
        == 422
    )
    assert (
        api_client.patch(
            f"/api/v1/cronograma/{v1_id}",
            headers=h_ger,
            json={"auditoria_id": aud_b["id"]},
        ).status_code
        == 422
    )
    assert (
        api_client.patch(
            "/api/v1/cronograma/999999",
            headers=h_ger,
            json={"situacao": "REALIZADA"},
        ).status_code
        == 404
    )

    # PATCH atualiza datas previstas (recalcula trimestre e dias úteis) e realizadas (calcula dias)
    upd = api_client.patch(
        f"/api/v1/cronograma/{v1_id}",
        headers=h_ger,
        json={
            "data_inicio_prevista": "2026-07-06",
            "data_fim_prevista": "2026-07-08",
            "data_inicio_realizada": "2026-07-06",
            "data_fim_realizada": "2026-07-10",
            "situacao": "REALIZADA",
            "observacao": "Executada integralmente.",
        },
    )
    assert upd.status_code == 200, upd.text
    dados_upd = upd.json()
    assert dados_upd["trimestre"] == 3
    assert dados_upd["dias_uteis_previstos"] == 3
    assert dados_upd["dias_uteis_realizados"] == 5
    assert dados_upd["situacao"] == "REALIZADA"
    assert dados_upd["observacao"] == "Executada integralmente."

    # PATCH com dias_uteis_previstos e dias_uteis_realizados explícitos
    upd_expl = api_client.patch(
        f"/api/v1/cronograma/{v2_id}",
        headers=h_adm,
        json={
            "dias_uteis_previstos": 4,
            "dias_uteis_realizados": 3,
            "auditor_lider_id": auditor.id,
        },
    )
    assert upd_expl.status_code == 200, upd_expl.text
    assert upd_expl.json()["dias_uteis_previstos"] == 4
    assert upd_expl.json()["dias_uteis_realizados"] == 3

    # Conclui auditoria vinculada à visita 1 -> DELETE deve retornar 409
    avaliar_e_submeter(api_client, h_aud, aud_a)
    assert (
        api_client.post(f"/api/v1/auditorias/{aud_a['id']}/aprovar", headers=h_ger).status_code
        == 200
    )
    assert (
        api_client.post(
            f"/api/v1/auditorias/{aud_a['id']}/concluir",
            headers=h_ger,
            json={"contexto_apresentacao": "Encerrada."},
        ).status_code
        == 200
    )
    assert api_client.delete(f"/api/v1/cronograma/{v1_id}", headers=h_adm).status_code == 409

    # Visita sem auditoria concluída pode ser removida (204); inexistente -> 404
    assert api_client.delete(f"/api/v1/cronograma/{v2_id}", headers=h_adm).status_code == 204
    assert api_client.delete("/api/v1/cronograma/999999", headers=h_adm).status_code == 404


def test_cronograma_gerente_nao_vincula_auditoria_fora_da_sua_equipe(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    """Abuso BOLA: gerente só vincula ao cronograma auditoria dentro do seu alcance."""
    gerente = criar_usuario(db_session, codigo="GER-BO1", username="ger.bo1", role=Role.MANAGER)
    gerente_externo = criar_usuario(
        db_session, codigo="GER-BO2", username="ger.bo2", role=Role.MANAGER
    )
    auditor_da_equipe = criar_usuario(
        db_session,
        codigo="AUD-BO1",
        username="aud.bo1",
        role=Role.AUDITOR,
        gerente_id=gerente.id,
    )
    auditor_externo = criar_usuario(
        db_session,
        codigo="AUD-BO2",
        username="aud.bo2",
        role=Role.AUDITOR,
        gerente_id=gerente_externo.id,
    )
    categoria = criar_categoria(db_session, "Cronograma BOLA")
    filial = criar_filial(db_session, "Filial Cron BOLA")

    h_ger = headers_de(gerente, test_settings)
    auditoria_da_equipe = abrir_auditoria(
        api_client,
        headers_de(auditor_da_equipe, test_settings),
        categoria=categoria,
        filial=filial,
        data_inicio="2026-06-01",
    )
    auditoria_externa = abrir_auditoria(
        api_client,
        headers_de(auditor_externo, test_settings),
        categoria=categoria,
        filial=filial,
        data_inicio="2026-06-01",
    )
    corpo_base = {
        "filial_id": filial.id,
        "data_inicio_prevista": "2026-06-01",
        "data_fim_prevista": "2026-06-05",
    }

    bloqueada_na_criacao = api_client.post(
        "/api/v1/cronograma",
        headers=h_ger,
        json={**corpo_base, "auditoria_id": auditoria_externa["id"]},
    )
    assert bloqueada_na_criacao.status_code == 403

    criada = api_client.post(
        "/api/v1/cronograma",
        headers=h_ger,
        json={**corpo_base, "auditoria_id": auditoria_da_equipe["id"]},
    )
    assert criada.status_code == 201, criada.text

    bloqueada_na_atualizacao = api_client.patch(
        f"/api/v1/cronograma/{criada.json()['id']}",
        headers=h_ger,
        json={"auditoria_id": auditoria_externa["id"]},
    )
    assert bloqueada_na_atualizacao.status_code == 403
