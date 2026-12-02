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


def _extrair_primeira_atividade_id(auditoria: dict[str, object]) -> int:
    atividades = auditoria["atividades"]
    assert isinstance(atividades, list) and atividades
    primeira = atividades[0]
    assert isinstance(primeira, dict)
    atividade_id = primeira["id"]
    assert isinstance(atividade_id, int)
    return atividade_id


def test_ciclo_completo_anotacao_revisao_contadores_e_marcar_lida(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    gerente = criar_usuario(db_session, codigo="GER-ANOT1", username="ger.anot1", role=Role.MANAGER)
    auditor = criar_usuario(
        db_session,
        codigo="AUD-ANOT1",
        username="aud.anot1",
        role=Role.AUDITOR,
        gerente_id=gerente.id,
    )
    categoria = criar_categoria(db_session, "Revisão Item a Item")
    filial = criar_filial(db_session, "Filial Anotação 1")

    h_aud = headers_de(auditor, test_settings)
    h_ger = headers_de(gerente, test_settings)

    auditoria = abrir_auditoria(api_client, h_aud, categoria=categoria, filial=filial)
    auditoria_id = auditoria["id"]
    atividade_id = _extrair_primeira_atividade_id(auditoria)

    # Inicialmente contadores zerados
    detalhe_inicial = api_client.get(f"/api/v1/auditorias/{auditoria_id}", headers=h_aud)
    assert detalhe_inicial.status_code == 200
    ativ_inicial = detalhe_inicial.json()["atividades"][0]
    assert ativ_inicial["anotacoes_abertas_count"] == 0
    assert ativ_inicial["anotacoes_nao_lidas_count"] == 0

    # Gerente cria anotação (ABERTA, não lida)
    criacao = api_client.post(
        f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes",
        headers=h_ger,
        json={"obs_revisor": "  Detalhar evidência fotográfica do caixa.  "},
    )
    assert criacao.status_code == 201, criacao.text
    anot = criacao.json()
    anotacao_id = anot["id"]
    assert anot["atividade_id"] == atividade_id
    assert anot["revisor_id"] == gerente.id
    assert anot["revisor_nome"] == gerente.nome_completo
    assert anot["obs_revisor"] == "Detalhar evidência fotográfica do caixa."
    assert anot["obs_auditor"] is None
    assert anot["respondido_por_id"] is None
    assert anot["respondido_por_nome"] is None
    assert anot["respondido_em"] is None
    assert anot["situacao"] == "ABERTA"
    assert anot["lido_por_id"] is None
    assert anot["lido_por_nome"] is None
    assert anot["lido_em"] is None

    # Contadores refletidos em GET /auditorias/{id}
    detalhe_aberta = api_client.get(f"/api/v1/auditorias/{auditoria_id}", headers=h_aud)
    assert detalhe_aberta.status_code == 200
    ativ_aberta = detalhe_aberta.json()["atividades"][0]
    assert ativ_aberta["anotacoes_abertas_count"] == 1
    assert ativ_aberta["anotacoes_nao_lidas_count"] == 1

    # Listagem paginada
    listagem = api_client.get(
        f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes?page=1&size=10",
        headers=h_aud,
    )
    assert listagem.status_code == 200, listagem.text
    pagina = listagem.json()
    assert pagina["total"] == 1
    assert len(pagina["items"]) == 1
    assert pagina["items"][0]["id"] == anotacao_id

    # Auditor marca como lida (idempotente)
    lida_1 = api_client.post(
        f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes/{anotacao_id}/marcar-lida",
        headers=h_aud,
    )
    assert lida_1.status_code == 200, lida_1.text
    dados_lida_1 = lida_1.json()
    assert dados_lida_1["lido_por_id"] == auditor.id
    assert dados_lida_1["lido_por_nome"] == auditor.nome_completo
    assert dados_lida_1["lido_em"] is not None

    lida_2 = api_client.post(
        f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes/{anotacao_id}/marcar-lida",
        headers=h_ger,
    )
    assert lida_2.status_code == 200
    assert lida_2.json()["lido_por_id"] == auditor.id
    assert lida_2.json()["lido_em"] == dados_lida_1["lido_em"]

    # Contador nao_lidas zerou, abertas continua 1
    detalhe_lida = api_client.get(f"/api/v1/auditorias/{auditoria_id}", headers=h_aud)
    assert detalhe_lida.status_code == 200
    ativ_lida = detalhe_lida.json()["atividades"][0]
    assert ativ_lida["anotacoes_abertas_count"] == 1
    assert ativ_lida["anotacoes_nao_lidas_count"] == 0

    # Auditor responde (ABERTA -> RESPONDIDA)
    resposta = api_client.patch(
        f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes/{anotacao_id}/responder",
        headers=h_aud,
        json={"obs_auditor": "  Evidência anexada ao relatório.  "},
    )
    assert resposta.status_code == 200, resposta.text
    dados_resp = resposta.json()
    assert dados_resp["situacao"] == "RESPONDIDA"
    assert dados_resp["obs_auditor"] == "Evidência anexada ao relatório."
    assert dados_resp["respondido_por_id"] == auditor.id
    assert dados_resp["respondido_por_nome"] == auditor.nome_completo
    assert dados_resp["respondido_em"] is not None

    # RESPONDIDA ainda conta como aberta (!= SANADA)
    detalhe_resp = api_client.get(f"/api/v1/auditorias/{auditoria_id}", headers=h_aud)
    assert detalhe_resp.json()["atividades"][0]["anotacoes_abertas_count"] == 1

    # Gerente sana a anotação (RESPONDIDA -> SANADA)
    sanada = api_client.post(
        f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes/{anotacao_id}/sanar",
        headers=h_ger,
    )
    assert sanada.status_code == 200, sanada.text
    assert sanada.json()["situacao"] == "SANADA"

    # Contadores zerados após sanar
    detalhe_sanada = api_client.get(f"/api/v1/auditorias/{auditoria_id}", headers=h_aud)
    assert detalhe_sanada.json()["atividades"][0]["anotacoes_abertas_count"] == 0
    assert detalhe_sanada.json()["atividades"][0]["anotacoes_nao_lidas_count"] == 0

    # Tentar responder anotação já SANADA retorna 409
    resp_sanada = api_client.patch(
        f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes/{anotacao_id}/responder",
        headers=h_aud,
        json={"obs_auditor": "Tentativa após sanada"},
    )
    assert resp_sanada.status_code == 409


def test_permissoes_auditor_e_anti_idor_anotacoes(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    gerente_a = criar_usuario(
        db_session, codigo="GER-IDOR1", username="ger.idor1", role=Role.MANAGER
    )
    gerente_b = criar_usuario(
        db_session, codigo="GER-IDOR2", username="ger.idor2", role=Role.MANAGER
    )
    auditor_a = criar_usuario(
        db_session,
        codigo="AUD-IDOR1",
        username="aud.idor1",
        role=Role.AUDITOR,
        gerente_id=gerente_a.id,
    )
    auditor_b = criar_usuario(
        db_session,
        codigo="AUD-IDOR2",
        username="aud.idor2",
        role=Role.AUDITOR,
        gerente_id=gerente_b.id,
    )
    categoria = criar_categoria(db_session, "Segurança Anotações")
    filial = criar_filial(db_session, "Filial IDOR Anot")

    h_aud_a = headers_de(auditor_a, test_settings)
    h_ger_a = headers_de(gerente_a, test_settings)
    h_aud_b = headers_de(auditor_b, test_settings)
    h_ger_b = headers_de(gerente_b, test_settings)

    auditoria = abrir_auditoria(api_client, h_aud_a, categoria=categoria, filial=filial)
    auditoria_id = auditoria["id"]
    atividade_id = _extrair_primeira_atividade_id(auditoria)

    # AUDITOR não pode criar anotação (403)
    aud_cria = api_client.post(
        f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes",
        headers=h_aud_a,
        json={"obs_revisor": "Auditor tentando criar anotação"},
    )
    assert aud_cria.status_code == 403

    # Gerente A cria anotação válida
    criacao = api_client.post(
        f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes",
        headers=h_ger_a,
        json={"obs_revisor": "Ajustar critério de amostragem."},
    )
    assert criacao.status_code == 201
    anotacao_id = criacao.json()["id"]

    # AUDITOR não pode sanar anotação (403)
    aud_sana = api_client.post(
        f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes/{anotacao_id}/sanar",
        headers=h_aud_a,
    )
    assert aud_sana.status_code == 403

    # Anti-IDOR: auditor B e gerente B fora do alcance recebem 403 em todos os endpoints
    for h_externo in (h_aud_b, h_ger_b):
        assert (
            api_client.get(
                f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes",
                headers=h_externo,
            ).status_code
            == 403
        )
        assert (
            api_client.post(
                f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes",
                headers=h_externo,
                json={"obs_revisor": "Tentativa indevida de outro usuário"},
            ).status_code
            == 403
        )
        assert (
            api_client.patch(
                f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes/{anotacao_id}/responder",
                headers=h_externo,
                json={"obs_auditor": "Resposta indevida"},
            ).status_code
            == 403
        )
        assert (
            api_client.post(
                f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes/{anotacao_id}/sanar",
                headers=h_externo,
            ).status_code
            == 403
        )
        assert (
            api_client.post(
                f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes/{anotacao_id}/marcar-lida",
                headers=h_externo,
            ).status_code
            == 403
        )


def test_bloqueio_estado_concluido_aprovado_validacao_e_404(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    admin = criar_usuario(db_session, codigo="ADM-ANOT1", username="adm.anot1", role=Role.ADMIN)
    auditor = criar_usuario(db_session, codigo="AUD-ANOT2", username="aud.anot2", role=Role.AUDITOR)
    categoria = criar_categoria(db_session, "Estados Anotações")
    filial = criar_filial(db_session, "Filial Estados Anot")

    h_adm = headers_de(admin, test_settings)
    h_aud = headers_de(auditor, test_settings)

    auditoria = abrir_auditoria(api_client, h_aud, categoria=categoria, filial=filial)
    auditoria_id = auditoria["id"]
    atividade_id = _extrair_primeira_atividade_id(auditoria)

    # Validação de texto curto/espaços (422)
    curta_rev = api_client.post(
        f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes",
        headers=h_adm,
        json={"obs_revisor": "   abc   "},
    )
    assert curta_rev.status_code == 422

    # Admin cria anotação enquanto EM_ELABORACAO
    criacao = api_client.post(
        f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes",
        headers=h_adm,
        json={"obs_revisor": "Revisar texto das conclusões técnicas."},
    )
    assert criacao.status_code == 201
    anotacao_id = criacao.json()["id"]

    # Validação de resposta curta/espaços (422)
    curta_aud = api_client.patch(
        f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes/{anotacao_id}/responder",
        headers=h_aud,
        json={"obs_auditor": " a "},
    )
    assert curta_aud.status_code == 422

    # 404 para recursos inexistentes
    assert (
        api_client.get(
            f"/api/v1/auditorias/999999/atividades/{atividade_id}/anotacoes",
            headers=h_adm,
        ).status_code
        == 404
    )
    assert (
        api_client.get(
            f"/api/v1/auditorias/{auditoria_id}/atividades/999999/anotacoes",
            headers=h_adm,
        ).status_code
        == 404
    )
    assert (
        api_client.post(
            f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes/999999/marcar-lida",
            headers=h_adm,
        ).status_code
        == 404
    )

    # Submete e aprova -> responder em APROVADO retorna 409
    avaliar_e_submeter(api_client, h_aud, auditoria)
    aprov = api_client.post(f"/api/v1/auditorias/{auditoria_id}/aprovar", headers=h_adm)
    assert aprov.status_code == 200, aprov.text

    resp_aprov = api_client.patch(
        f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes/{anotacao_id}/responder",
        headers=h_aud,
        json={"obs_auditor": "Resposta em relatório aprovado"},
    )
    assert resp_aprov.status_code == 409

    # Conclui auditoria -> criar, responder e sanar retornam 409
    concl = api_client.post(
        f"/api/v1/auditorias/{auditoria_id}/concluir",
        headers=h_adm,
        json={"contexto_apresentacao": "Apresentado em comitê executivo."},
    )
    assert concl.status_code == 200, concl.text

    assert (
        api_client.post(
            f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes",
            headers=h_adm,
            json={"obs_revisor": "Nova anotação após conclusão"},
        ).status_code
        == 409
    )
    assert (
        api_client.patch(
            f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes/{anotacao_id}/responder",
            headers=h_adm,
            json={"obs_auditor": "Resposta após conclusão"},
        ).status_code
        == 409
    )
    assert (
        api_client.post(
            f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes/{anotacao_id}/sanar",
            headers=h_adm,
        ).status_code
        == 409
    )
