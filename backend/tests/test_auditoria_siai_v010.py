from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.domain.enums import Role, StatusAuditoria
from app.models.entities import Auditoria, CatalogoAtividadePadrao
from app.repositories.filial_catalogo_repo import substituir_vinculos_filial_catalogo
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


def _atualizar_modelos_pta(
    db_session: Session,
    item: CatalogoAtividadePadrao,
    *,
    teste_modelo: str,
    extensao_modelo: str,
    criterio_modelo: str,
    observacao_modelo: str,
) -> CatalogoAtividadePadrao:
    item.teste_modelo = teste_modelo
    item.extensao_modelo = extensao_modelo
    item.criterio_modelo = criterio_modelo
    item.observacao_modelo = observacao_modelo
    db_session.commit()
    db_session.refresh(item)
    return item


def test_pre_preenchimento_automatico_pta_na_abertura_e_atividade_extra(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    auditor = criar_usuario(db_session, codigo="AUD-PTA1", username="aud.pta1", role=Role.AUDITOR)
    categoria = criar_categoria(db_session, "SIAI PTA")
    tipo = garantir_tipo_negocio_geral(db_session)

    extensao_longa = "E" * 240
    item_pacote = criar_catalogo_atividade(
        db_session,
        tipo_negocio=tipo,
        titulo="Conferência de Caixa",
        descricao="Descrição legada",
        peso=Decimal("2.0"),
    )
    _atualizar_modelos_pta(
        db_session,
        item_pacote,
        teste_modelo="Realizar contagem física do caixa e confrontar com razão contábil.",
        extensao_modelo=extensao_longa,
        criterio_modelo="100% dos movimentos dos últimos 30 dias.",
        observacao_modelo="Registrar divergências acima de R$ 50,00.",
    )

    item_extra = criar_catalogo_atividade(
        db_session,
        tipo_negocio=tipo,
        titulo="Revisão de Inventário Extra",
        descricao="Descrição extra",
        peso=Decimal("1.5"),
    )
    _atualizar_modelos_pta(
        db_session,
        item_extra,
        teste_modelo="Amostragem de itens curva A no estoque.",
        extensao_modelo="Último trimestre fechado",
        criterio_modelo="Amostra aleatória de 25 itens.",
        observacao_modelo="Confrontar com relatório do ERP.",
    )

    filial = criar_filial(db_session, "Filial PTA")
    substituir_vinculos_filial_catalogo(
        db_session,
        filial_id=filial.id,
        catalogo_ids=[item_pacote.id],
    )
    db_session.commit()

    headers = headers_de(auditor, test_settings)
    auditoria = abrir_auditoria(api_client, headers, categoria=categoria, filial=filial)

    atividades = auditoria["atividades"]
    assert isinstance(atividades, list)
    assert len(atividades) == 1
    primeira = atividades[0]
    assert primeira["testes_realizados"] == (
        "Realizar contagem física do caixa e confrontar com razão contábil."
    )
    assert primeira["extensao_exames"] == extensao_longa[:200]
    assert len(primeira["extensao_exames"]) == 200
    assert primeira["criterio_amostragem"] == "100% dos movimentos dos últimos 30 dias."
    assert primeira["observacao_resumo"] == "Registrar divergências acima de R$ 50,00."

    inclusao = api_client.post(
        f"/api/v1/auditorias/{auditoria['id']}/atividades/catalogo",
        headers=headers,
        json={"catalogo_atividade_id": item_extra.id, "perpetuar_na_unidade": False},
    )
    assert inclusao.status_code == 201, inclusao.text
    atividades_pos = inclusao.json()["atividades"]
    extra = next(a for a in atividades_pos if a["catalogo_atividade_id"] == item_extra.id)
    assert extra["testes_realizados"] == "Amostragem de itens curva A no estoque."
    assert extra["extensao_exames"] == "Último trimestre fechado"
    assert extra["criterio_amostragem"] == "Amostra aleatória de 25 itens."
    assert extra["observacao_resumo"] == "Confrontar com relatório do ERP."


def test_atividade_periodo_abrangido_horas_gastas_e_validacao_negativa(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    auditor = criar_usuario(db_session, codigo="AUD-8C", username="aud.8c", role=Role.AUDITOR)
    categoria = criar_categoria(db_session, "8 Colunas")
    filial = criar_filial(db_session, "Filial 8 Colunas")
    headers = headers_de(auditor, test_settings)

    auditoria = abrir_auditoria(api_client, headers, categoria=categoria, filial=filial)
    auditoria_id = auditoria["id"]

    # Criação com horas_gastas negativo deve falhar com 422
    negativo_create = api_client.post(
        f"/api/v1/auditorias/{auditoria_id}/atividades",
        headers=headers,
        json={
            "atividade_desc": "Atividade com horas negativas",
            "periodo_abrangido": "Jan/2026 a Mar/2026",
            "horas_gastas": "-1.50",
        },
    )
    assert negativo_create.status_code == 422

    # Criação válida com periodo_abrangido e horas_gastas
    criacao = api_client.post(
        f"/api/v1/auditorias/{auditoria_id}/atividades",
        headers=headers,
        json={
            "atividade_desc": "Verificação de contratos",
            "periodo_abrangido": "01/2026 a 03/2026",
            "horas_gastas": "4.25",
            "situacao": "SEM_IRREGULARIDADES",
        },
    )
    assert criacao.status_code == 201, criacao.text
    atividades = criacao.json()["atividades"]
    avulsa = next(a for a in atividades if a["atividade_desc"] == "Verificação de contratos")
    assert avulsa["periodo_abrangido"] == "01/2026 a 03/2026"
    assert Decimal(str(avulsa["horas_gastas"])) == Decimal("4.25")

    # Atualização com horas_gastas negativo deve falhar com 422
    negativo_patch = api_client.patch(
        f"/api/v1/auditorias/{auditoria_id}/atividades/{avulsa['id']}",
        headers=headers,
        json={"horas_gastas": "-0.01"},
    )
    assert negativo_patch.status_code == 422

    # Atualização válida dos novos campos e limpeza opcional
    edicao = api_client.patch(
        f"/api/v1/auditorias/{auditoria_id}/atividades/{avulsa['id']}",
        headers=headers,
        json={
            "periodo_abrangido": "1º Trimestre/2026",
            "horas_gastas": "6.50",
        },
    )
    assert edicao.status_code == 200, edicao.text
    avulsa_editada = next(a for a in edicao.json()["atividades"] if a["id"] == avulsa["id"])
    assert avulsa_editada["periodo_abrangido"] == "1º Trimestre/2026"
    assert Decimal(str(avulsa_editada["horas_gastas"])) == Decimal("6.50")


def test_auditoria_textos_e_equipe_participante_validacoes_e_bloqueios(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    auditor = criar_usuario(db_session, codigo="AUD-EQ1", username="aud.eq1", role=Role.AUDITOR)
    outro_auditor = criar_usuario(
        db_session, codigo="AUD-EQ2", username="aud.eq2", role=Role.AUDITOR
    )
    colab1 = criar_usuario(db_session, codigo="COL-01", username="col.01", role=Role.AUDITOR)
    colab1.cargo_funcional = "Auditor Sênior"
    colab2 = criar_usuario(db_session, codigo="COL-02", username="col.02", role=Role.MANAGER)
    colab2.cargo_funcional = "Coordenador"
    inativo = criar_usuario(
        db_session,
        codigo="COL-IN",
        username="col.in",
        role=Role.AUDITOR,
        ativo=False,
    )
    db_session.commit()

    categoria = criar_categoria(db_session, "Equipe")
    filial = criar_filial(db_session, "Filial Equipe")
    headers = headers_de(auditor, test_settings)
    headers_outro = headers_de(outro_auditor, test_settings)

    auditoria = abrir_auditoria(api_client, headers, categoria=categoria, filial=filial)
    auditoria_id = auditoria["id"]

    # Anti-IDOR: outro auditor não pode editar
    idor = api_client.patch(
        f"/api/v1/auditorias/{auditoria_id}",
        headers=headers_outro,
        json={"texto_introdutorio": "Tentativa não autorizada"},
    )
    assert idor.status_code == 403

    # IDs duplicados ou <= 0 retornam 422
    duplicado = api_client.patch(
        f"/api/v1/auditorias/{auditoria_id}",
        headers=headers,
        json={"equipe_participante_ids": [colab1.id, colab1.id]},
    )
    assert duplicado.status_code == 422

    invalido_zero = api_client.patch(
        f"/api/v1/auditorias/{auditoria_id}",
        headers=headers,
        json={"equipe_participante_ids": [0]},
    )
    assert invalido_zero.status_code == 422

    # Usuário inexistente ou inativo retorna 422
    inexistente = api_client.patch(
        f"/api/v1/auditorias/{auditoria_id}",
        headers=headers,
        json={"equipe_participante_ids": [999_999]},
    )
    assert inexistente.status_code == 422

    resp_inativo = api_client.patch(
        f"/api/v1/auditorias/{auditoria_id}",
        headers=headers,
        json={"equipe_participante_ids": [inativo.id]},
    )
    assert resp_inativo.status_code == 422

    # Atualização válida de textos e equipe
    resp_ok = api_client.patch(
        f"/api/v1/auditorias/{auditoria_id}",
        headers=headers,
        json={
            "texto_introdutorio": "Introdução oficial da auditoria operacional.",
            "sugestoes_orientacoes": "Orientar liderança sobre segregação de funções.",
            "equipe_participante_ids": [colab2.id, colab1.id],
        },
    )
    assert resp_ok.status_code == 200, resp_ok.text
    corpo = resp_ok.json()
    assert corpo["texto_introdutorio"] == "Introdução oficial da auditoria operacional."
    assert corpo["sugestoes_orientacoes"] == "Orientar liderança sobre segregação de funções."
    assert [m["id"] for m in corpo["equipe_participante"]] == sorted([colab1.id, colab2.id])
    assert corpo["equipe_participante"][0]["cargo_funcional"] in {"Auditor Sênior", "Coordenador"}

    # Sincronização da equipe removendo um colaborador e mantendo textos intactos
    resp_sync = api_client.patch(
        f"/api/v1/auditorias/{auditoria_id}",
        headers=headers,
        json={"equipe_participante_ids": [colab1.id]},
    )
    assert resp_sync.status_code == 200, resp_sync.text
    corpo_sync = resp_sync.json()
    assert [m["id"] for m in corpo_sync["equipe_participante"]] == [colab1.id]
    assert corpo_sync["texto_introdutorio"] == "Introdução oficial da auditoria operacional."

    # Limpeza completa da equipe participante
    resp_limpa = api_client.patch(
        f"/api/v1/auditorias/{auditoria_id}",
        headers=headers,
        json={"equipe_participante_ids": []},
    )
    assert resp_limpa.status_code == 200, resp_limpa.text
    assert resp_limpa.json()["equipe_participante"] == []

    # Fora de EM_ELABORACAO retorna 409 Conflict
    avaliar_e_submeter(api_client, headers, corpo_sync)
    bloqueado = api_client.patch(
        f"/api/v1/auditorias/{auditoria_id}",
        headers=headers,
        json={"sugestoes_orientacoes": "Alteração após submissão"},
    )
    assert bloqueado.status_code == 409


def test_historico_visitas_atividade_retorna_ate_2_anteriores_e_bloqueia_idor(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    auditor = criar_usuario(db_session, codigo="AUD-HV1", username="aud.hv1", role=Role.AUDITOR)
    intruso = criar_usuario(db_session, codigo="AUD-HV2", username="aud.hv2", role=Role.AUDITOR)
    categoria = criar_categoria(db_session, "Histórico Visitas")
    tipo = garantir_tipo_negocio_geral(db_session)
    item = criar_catalogo_atividade(
        db_session,
        tipo_negocio=tipo,
        titulo="Tesouraria",
        peso=Decimal("1.0"),
    )
    filial_alvo = criar_filial(db_session, "Filial Histórico Alvo")
    filial_outra = criar_filial(db_session, "Filial Histórico Outra")
    substituir_vinculos_filial_catalogo(
        db_session, filial_id=filial_alvo.id, catalogo_ids=[item.id]
    )
    substituir_vinculos_filial_catalogo(
        db_session, filial_id=filial_outra.id, catalogo_ids=[item.id]
    )
    db_session.commit()

    headers = headers_de(auditor, test_settings)
    headers_intruso = headers_de(intruso, test_settings)

    # 3 visitas anteriores na mesma filial + 1 em outra filial
    v1 = abrir_auditoria(
        api_client, headers, categoria=categoria, filial=filial_alvo, data_inicio="2025-01-10"
    )
    v2 = abrir_auditoria(
        api_client, headers, categoria=categoria, filial=filial_alvo, data_inicio="2025-06-15"
    )
    v3 = abrir_auditoria(
        api_client, headers, categoria=categoria, filial=filial_alvo, data_inicio="2026-01-20"
    )
    abrir_auditoria(
        api_client, headers, categoria=categoria, filial=filial_outra, data_inicio="2026-02-01"
    )

    for visita, obs, horas in [
        (v1, "Visita 1 antiga", "2.00"),
        (v2, "Visita 2 intermediária", "3.50"),
        (v3, "Visita 3 mais recente", "5.00"),
    ]:
        ativs = visita["atividades"]
        assert isinstance(ativs, list)
        resp_p = api_client.patch(
            f"/api/v1/auditorias/{visita['id']}/atividades/{ativs[0]['id']}",
            headers=headers,
            json={
                "situacao": "SEM_IRREGULARIDADES",
                "observacao_resumo": obs,
                "horas_gastas": horas,
            },
        )
        assert resp_p.status_code == 200, resp_p.text

    atual = abrir_auditoria(
        api_client, headers, categoria=categoria, filial=filial_alvo, data_inicio="2026-06-10"
    )
    ativs_atual = atual["atividades"]
    assert isinstance(ativs_atual, list)
    atividade_atual_id = ativs_atual[0]["id"]

    # Anti-IDOR: intruso recebe 403
    resp_idor = api_client.get(
        f"/api/v1/auditorias/{atual['id']}/atividades/{atividade_atual_id}/historico-visitas",
        headers=headers_intruso,
    )
    assert resp_idor.status_code == 403

    # Retorna no máximo 2 visitas anteriores ordenadas por data_inicio DESC, id DESC
    resp_hist = api_client.get(
        f"/api/v1/auditorias/{atual['id']}/atividades/{atividade_atual_id}/historico-visitas",
        headers=headers,
    )
    assert resp_hist.status_code == 200, resp_hist.text
    corpo = resp_hist.json()
    assert corpo["atividade_id"] == atividade_atual_id
    assert corpo["catalogo_atividade_uuid"] == str(item.uuid)
    assert len(corpo["visitas"]) == 2
    assert [v["auditoria_id"] for v in corpo["visitas"]] == [v3["id"], v2["id"]]
    assert corpo["visitas"][0]["observacao_resumo"] == "Visita 3 mais recente"
    assert corpo["visitas"][1]["observacao_resumo"] == "Visita 2 intermediária"

    # Atividade avulsa (sem catálogo) retorna lista vazia
    criacao_avulsa = api_client.post(
        f"/api/v1/auditorias/{atual['id']}/atividades",
        headers=headers,
        json={"atividade_desc": "Atividade avulsa sem histórico"},
    )
    assert criacao_avulsa.status_code == 201
    avulsa = next(
        a
        for a in criacao_avulsa.json()["atividades"]
        if a["atividade_desc"] == "Atividade avulsa sem histórico"
    )
    resp_avulsa = api_client.get(
        f"/api/v1/auditorias/{atual['id']}/atividades/{avulsa['id']}/historico-visitas",
        headers=headers,
    )
    assert resp_avulsa.status_code == 200
    assert resp_avulsa.json() == {
        "atividade_id": avulsa["id"],
        "catalogo_atividade_uuid": None,
        "visitas": [],
    }


def test_historico_visitas_oculta_rascunho_de_outro_auditor_e_mostra_concluido(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    """Abuso BOLA: auditor não lê rascunho alheio da mesma filial; concluído é histórico comum."""
    dono = criar_usuario(db_session, codigo="AUD-BO1", username="aud.bo1", role=Role.AUDITOR)
    colega = criar_usuario(db_session, codigo="AUD-BO2", username="aud.bo2", role=Role.AUDITOR)
    categoria = criar_categoria(db_session, "Histórico BOLA")
    tipo = garantir_tipo_negocio_geral(db_session)
    item = criar_catalogo_atividade(
        db_session, tipo_negocio=tipo, titulo="Estoque", peso=Decimal("1.0")
    )
    filial = criar_filial(db_session, "Filial Histórico BOLA")
    substituir_vinculos_filial_catalogo(db_session, filial_id=filial.id, catalogo_ids=[item.id])
    db_session.commit()

    headers_dono = headers_de(dono, test_settings)
    headers_colega = headers_de(colega, test_settings)

    def preencher(visita: dict[str, object], headers: dict[str, str], obs: str) -> None:
        ativs = visita["atividades"]
        assert isinstance(ativs, list)
        resposta = api_client.patch(
            f"/api/v1/auditorias/{visita['id']}/atividades/{ativs[0]['id']}",
            headers=headers,
            json={"situacao": "SEM_IRREGULARIDADES", "observacao_resumo": obs},
        )
        assert resposta.status_code == 200, resposta.text

    rascunho_alheio = abrir_auditoria(
        api_client, headers_colega, categoria=categoria, filial=filial, data_inicio="2026-03-01"
    )
    preencher(rascunho_alheio, headers_colega, "Rascunho confidencial do colega")

    concluido_alheio = abrir_auditoria(
        api_client, headers_colega, categoria=categoria, filial=filial, data_inicio="2026-02-01"
    )
    preencher(concluido_alheio, headers_colega, "Relatório concluído do colega")
    registro = db_session.get(Auditoria, concluido_alheio["id"])
    assert registro is not None
    registro.status = StatusAuditoria.CONCLUIDO
    db_session.commit()

    rascunho_proprio = abrir_auditoria(
        api_client, headers_dono, categoria=categoria, filial=filial, data_inicio="2026-01-05"
    )
    preencher(rascunho_proprio, headers_dono, "Meu rascunho anterior")

    atual = abrir_auditoria(
        api_client, headers_dono, categoria=categoria, filial=filial, data_inicio="2026-06-10"
    )
    atividades = atual["atividades"]
    assert isinstance(atividades, list)

    resposta = api_client.get(
        f"/api/v1/auditorias/{atual['id']}/atividades/{atividades[0]['id']}/historico-visitas",
        headers=headers_dono,
    )

    assert resposta.status_code == 200, resposta.text
    observacoes = {v["observacao_resumo"] for v in resposta.json()["visitas"]}
    assert "Rascunho confidencial do colega" not in observacoes
    assert "Relatório concluído do colega" in observacoes
    assert "Meu rascunho anterior" in observacoes


def test_criar_auditoria_deduplica_id_repetido_entre_extras_e_perpetuar(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    auditor = criar_usuario(db_session, codigo="AUD-DD1", username="aud.dd1", role=Role.AUDITOR)
    categoria = criar_categoria(db_session, "Dedup Catálogo")
    tipo = garantir_tipo_negocio_geral(db_session)
    item = criar_catalogo_atividade(
        db_session, tipo_negocio=tipo, titulo="Conferência Duplicada", peso=Decimal("1.0")
    )
    filial = criar_filial(db_session, "Filial Dedup")
    db_session.commit()

    resposta = api_client.post(
        "/api/v1/auditorias",
        headers=headers_de(auditor, test_settings),
        json={
            "categoria_id": categoria.id,
            "filial_id": filial.id,
            "data_inicio": "2026-06-10",
            "catalogo_somente_auditoria_ids": [item.id],
            "catalogo_perpetuar_unidade_ids": [item.id],
        },
    )
    assert resposta.status_code == 201, resposta.text
    atividades = resposta.json()["atividades"]
    assert len(atividades) == 1
    assert atividades[0]["catalogo_atividade_uuid"] == str(item.uuid)
