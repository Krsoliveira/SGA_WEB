from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.domain.enums import Role, StatusAuditoria, StatusPOP
from app.models.entities import Auditoria, SequenciaRelatorioAnual, TipoNegocio, TrilhaAuditoria
from tests.helpers import (
    abrir_auditoria,
    avaliar_e_submeter,
    criar_catalogo_atividade,
    criar_categoria,
    criar_filial,
    criar_pop,
    criar_usuario,
    garantir_tipo_negocio_geral,
    headers_de,
)


def test_abertura_herda_catalogo_ativo_do_tipo_da_filial_e_numera_por_exercicio(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    ano = datetime.now(UTC).year
    auditor = criar_usuario(db_session, codigo="AUD-A1", username="aud.a1", role=Role.AUDITOR)
    admin = criar_usuario(db_session, codigo="ADM-A1", username="adm.a1", role=Role.ADMIN)
    categoria = criar_categoria(db_session, "Caixa")
    criar_categoria(db_session, "Estoque")
    tipo_geral = garantir_tipo_negocio_geral(db_session)
    catalogo_ativo = criar_catalogo_atividade(
        db_session,
        tipo_negocio=tipo_geral,
        titulo="Atividade padrão publicada",
        descricao="Passo 1\nPasso 2",
    )
    criar_catalogo_atividade(
        db_session,
        tipo_negocio=tipo_geral,
        titulo="Atividade inativa",
        ativa=False,
    )
    tipo_log = TipoNegocio(codigo="LOG", nome="Logística", ativa=True)
    db_session.add(tipo_log)
    db_session.commit()
    criar_catalogo_atividade(
        db_session,
        tipo_negocio=tipo_log,
        titulo="Só para outro tipo",
    )
    filial = criar_filial(db_session, "Matriz")
    criar_pop(
        db_session,
        categoria=categoria,
        autor=admin,
        titulo="POP legado (não herdado)",
        status=StatusPOP.PUBLICADO,
        passos=["Procedimento POP"],
    )
    db_session.add(SequenciaRelatorioAnual(ano=ano - 1, ultimo_numero=41))
    db_session.commit()

    h_auditor = headers_de(auditor, test_settings)
    primeira = abrir_auditoria(api_client, h_auditor, categoria=categoria, filial=filial)
    segunda = abrir_auditoria(api_client, h_auditor, categoria=categoria, filial=filial)

    assert primeira["codigo_relatorio"] == f"{ano}.0001"
    assert segunda["codigo_relatorio"] == f"{ano}.0002"
    assert primeira["status"] == "EM_ELABORACAO"
    atividades = primeira["atividades"]
    assert isinstance(atividades, list)
    assert len(atividades) == 1
    assert atividades[0]["situacao"] == "PENDENTE"
    assert atividades[0]["atividade_desc"] == "Atividade padrão publicada"
    assert atividades[0]["testes_realizados"] == "Passo 1\nPasso 2"
    assert atividades[0]["catalogo_atividade_id"] == catalogo_ativo.id
    assert atividades[0]["catalogo_atividade_uuid"] == str(catalogo_ativo.uuid)
    assert atividades[0]["peso_catalogo"] == "1.000"
    assert atividades[0]["pop_origem_id"] is None

    db_session.expire_all()
    anterior = db_session.get(SequenciaRelatorioAnual, ano - 1)
    atual = db_session.get(SequenciaRelatorioAnual, ano)
    assert anterior is not None
    assert anterior.ultimo_numero == 41
    assert atual is not None
    assert atual.ultimo_numero == 2

    acoes = list(db_session.scalars(select(TrilhaAuditoria.acao)).all())
    assert acoes.count("CRIAR_AUDITORIA") == 2


def test_abertura_valida_referencias_responsavel_e_mass_assignment(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    auditor = criar_usuario(db_session, codigo="AUD-B1", username="aud.b1", role=Role.AUDITOR)
    inativo = criar_usuario(
        db_session, codigo="AUD-B2", username="aud.b2", role=Role.AUDITOR, ativo=False
    )
    admin = criar_usuario(db_session, codigo="ADM-B1", username="adm.b1", role=Role.ADMIN)
    categoria = criar_categoria(db_session, "Caixa")
    categoria_inativa = criar_categoria(db_session, "Antiga", ativa=False)
    filial = criar_filial(db_session, "Matriz")
    filial_inativa = criar_filial(db_session, "Fechada", ativa=False)
    h_auditor = headers_de(auditor, test_settings)
    h_admin = headers_de(admin, test_settings)

    base = {"categoria_id": categoria.id, "filial_id": filial.id, "data_inicio": "2026-05-10"}

    def abrir(headers: dict[str, str], **extra: object) -> int:
        resposta = api_client.post("/api/v1/auditorias", headers=headers, json={**base, **extra})
        return int(resposta.status_code)

    assert api_client.post("/api/v1/auditorias", json=base).status_code == 401
    assert abrir(h_auditor, status="APROVADO") == 422
    assert abrir(h_auditor, codigo_relatorio="1999.0001") == 422
    assert abrir(h_auditor, realizado_por_id=admin.id) == 403
    assert abrir(h_auditor, categoria_id=categoria_inativa.id) == 422
    assert abrir(h_auditor, categoria_id=99999) == 404
    assert abrir(h_auditor, filial_id=filial_inativa.id) == 422
    assert abrir(h_auditor, filial_id=99999) == 404
    assert abrir(h_admin, realizado_por_id=inativo.id) == 422
    assert abrir(h_admin, realizado_por_id=99999) == 404
    assert db_session.scalar(select(Auditoria.id)) is None

    delegada = abrir_auditoria(
        api_client,
        h_admin,
        categoria=categoria,
        filial=filial,
        realizado_por_id=auditor.id,
    )
    assert delegada["realizado_por_id"] == auditor.id
    # O número só é consumido por aberturas bem-sucedidas.
    assert str(delegada["codigo_relatorio"]).endswith(".0001")


def _avaliar_com_irregularidade(
    client: TestClient,
    headers: dict[str, str],
    auditoria_id: object,
    atividade_id: object,
) -> None:
    url = f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade_id}"
    somente_situacao = client.patch(url, headers=headers, json={"situacao": "IRREGULARIDADE_GRAVE"})
    assert somente_situacao.status_code == 200
    incompleta = client.patch(url, headers=headers, json={"recomendacao": "  "})
    assert incompleta.status_code == 422
    completa = client.patch(
        url,
        headers=headers,
        json={
            "nao_conformidade": "Divergência no fundo fixo.",
            "recomendacao": "Reconciliar diariamente.",
        },
    )
    assert completa.status_code == 200


def test_fluxo_completo_de_estados_com_bloqueios_e_segregacao(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    gerente = criar_usuario(db_session, codigo="GER-C1", username="ger.c1", role=Role.MANAGER)
    auditor = criar_usuario(
        db_session, codigo="AUD-C1", username="aud.c1", role=Role.AUDITOR, gerente_id=gerente.id
    )
    categoria = criar_categoria(db_session, "Caixa")
    filial = criar_filial(db_session, "Matriz")
    tipo_geral = garantir_tipo_negocio_geral(db_session)
    criar_catalogo_atividade(
        db_session,
        tipo_negocio=tipo_geral,
        titulo="Conferir fundo fixo",
        descricao="Contar valores",
    )
    h_auditor = headers_de(auditor, test_settings)
    h_gerente = headers_de(gerente, test_settings)

    auditoria = abrir_auditoria(api_client, h_auditor, categoria=categoria, filial=filial)
    auditoria_id = auditoria["id"]
    base = f"/api/v1/auditorias/{auditoria_id}"
    atividades = auditoria["atividades"]
    assert isinstance(atividades, list)
    atividade_id = atividades[0]["id"]

    # Submissão exige atividades avaliadas; a recusa não altera o estado.
    assert api_client.post(f"{base}/submeter", headers=h_auditor).status_code == 422
    _avaliar_com_irregularidade(api_client, h_auditor, auditoria_id, atividade_id)
    plano = api_client.put(
        f"{base}/plano-acao",
        headers=h_auditor,
        json={
            "descricao_acoes": "Reconciliar o fundo fixo diariamente",
            "prazo_alvo": "2026-08-01",
            "responsavel": "Gerente da filial",
        },
    )
    assert plano.status_code == 200
    assert (
        api_client.patch(f"{base}/atividades/99999", headers=h_auditor, json={}).status_code == 404
    )

    nova = api_client.post(
        f"{base}/atividades",
        headers=h_auditor,
        json={"atividade_desc": "Atividade extra", "situacao": "SEM_IRREGULIDADES"},
    )
    assert nova.status_code == 422
    nova = api_client.post(
        f"{base}/atividades",
        headers=h_auditor,
        json={"atividade_desc": "Atividade extra", "situacao": "SEM_IRREGULARIDADES"},
    )
    assert nova.status_code == 201
    extra = nova.json()["atividades"][-1]
    extra_id = extra["id"]
    assert extra["catalogo_atividade_id"] is None
    assert extra["catalogo_atividade_uuid"] is None
    assert api_client.delete(f"{base}/atividades/{extra_id}", headers=h_auditor).status_code == 204
    assert (
        api_client.patch(
            base, headers=h_auditor, json={"data_inicio": "2026-05-10", "data_final": "2026-05-01"}
        ).status_code
        == 422
    )
    assert (
        api_client.patch(base, headers=h_auditor, json={"data_final": "2026-05-20"}).status_code
        == 200
    )

    submetida = api_client.post(f"{base}/submeter", headers=h_auditor)
    assert submetida.status_code == 200
    assert submetida.json()["status"] == "PENDENTE_REVISAO"

    # Fora de EM_ELABORACAO nada é criado, editado ou removido.
    assert (
        api_client.patch(
            f"{base}/atividades/{atividade_id}", headers=h_auditor, json={"observacao_resumo": "x"}
        ).status_code
        == 409
    )
    assert (
        api_client.post(
            f"{base}/atividades", headers=h_auditor, json={"atividade_desc": "Fora de hora"}
        ).status_code
        == 409
    )
    assert (
        api_client.delete(f"{base}/atividades/{atividade_id}", headers=h_auditor).status_code == 409
    )
    assert (
        api_client.patch(base, headers=h_auditor, json={"data_final": "2026-06-01"}).status_code
        == 409
    )
    assert api_client.patch(base, headers=h_auditor, json={"status": "APROVADO"}).status_code == 422

    # O auditor responsável não revisa o próprio relatório.
    assert api_client.post(f"{base}/aprovar", headers=h_auditor).status_code == 403
    assert (
        api_client.post(
            f"{base}/rejeitar", headers=h_auditor, json={"notas_revisao": "Revisão indevida."}
        ).status_code
        == 403
    )

    curta = api_client.post(f"{base}/rejeitar", headers=h_gerente, json={"notas_revisao": "curto"})
    assert curta.status_code == 422
    assert api_client.get(base, headers=h_auditor).json()["status"] == "PENDENTE_REVISAO"
    rejeitada = api_client.post(
        f"{base}/rejeitar",
        headers=h_gerente,
        json={"notas_revisao": "Anexar o termo de contagem assinado."},
    )
    assert rejeitada.status_code == 200
    assert rejeitada.json()["status"] == "EM_ELABORACAO"
    assert rejeitada.json()["notas_revisao"] == "Anexar o termo de contagem assinado."

    assert api_client.post(f"{base}/submeter", headers=h_auditor).status_code == 200
    aprovada = api_client.post(f"{base}/aprovar", headers=h_gerente)
    assert aprovada.status_code == 200
    assert aprovada.json()["status"] == "APROVADO"
    assert aprovada.json()["aprovado_por_id"] == gerente.id
    assert api_client.post(f"{base}/aprovar", headers=h_gerente).status_code == 409

    assert (
        api_client.post(
            f"{base}/concluir", headers=h_auditor, json={"contexto_apresentacao": "   "}
        ).status_code
        == 422
    )
    concluida = api_client.post(
        f"{base}/concluir",
        headers=h_auditor,
        json={"contexto_apresentacao": "Apresentado à diretoria regional."},
    )
    assert concluida.status_code == 200
    assert concluida.json()["status"] == "CONCLUIDO"
    assert concluida.json()["concluido_em"] is not None
    assert concluida.json()["nota_final"] is not None

    # Relatório concluído é imutável.
    assert (
        api_client.patch(
            f"{base}/atividades/{atividade_id}", headers=h_auditor, json={"observacao_resumo": "x"}
        ).status_code
        == 409
    )
    assert (
        api_client.post(
            f"{base}/concluir", headers=h_auditor, json={"contexto_apresentacao": "De novo."}
        ).status_code
        == 409
    )
    registro = db_session.get(Auditoria, auditoria_id)
    assert registro is not None
    db_session.refresh(registro)
    assert registro.status == StatusAuditoria.CONCLUIDO


def test_segregacao_gerente_nao_aprova_proprio_e_admin_exige_justificativa(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    gerente = criar_usuario(db_session, codigo="GER-D1", username="ger.d1", role=Role.MANAGER)
    admin = criar_usuario(db_session, codigo="ADM-D1", username="adm.d1", role=Role.ADMIN)
    categoria = criar_categoria(db_session, "Caixa")
    filial = criar_filial(db_session, "Matriz")
    tipo_geral = garantir_tipo_negocio_geral(db_session)
    criar_catalogo_atividade(
        db_session,
        tipo_negocio=tipo_geral,
        titulo="POP base",
        descricao="Passo único",
    )
    h_gerente = headers_de(gerente, test_settings)
    h_admin = headers_de(admin, test_settings)

    do_gerente = abrir_auditoria(api_client, h_gerente, categoria=categoria, filial=filial)
    avaliar_e_submeter(api_client, h_gerente, do_gerente)
    url_gerente = f"/api/v1/auditorias/{do_gerente['id']}"
    assert api_client.post(f"{url_gerente}/aprovar", headers=h_gerente).status_code == 403
    assert api_client.post(f"{url_gerente}/aprovar", headers=h_admin).status_code == 200

    do_admin = abrir_auditoria(api_client, h_admin, categoria=categoria, filial=filial)
    avaliar_e_submeter(api_client, h_admin, do_admin)
    url_admin = f"/api/v1/auditorias/{do_admin['id']}"
    assert api_client.post(f"{url_admin}/aprovar", headers=h_admin).status_code == 422
    justificada = api_client.post(
        f"{url_admin}/aprovar",
        headers=h_admin,
        json={"justificativa_override": "Sem outro gestor ativo na filial."},
    )
    assert justificada.status_code == 200

    trilha = db_session.scalar(
        select(TrilhaAuditoria).where(
            TrilhaAuditoria.acao == "APROVAR_AUDITORIA",
            TrilhaAuditoria.entidade_id == do_admin["id"],
        )
    )
    assert trilha is not None
    assert trilha.detalhes is not None
    assert trilha.detalhes["override_administrativo"] is True

    # Conclusão forçada fora de APROVADO: só ADMIN, com justificativa.
    pendente = abrir_auditoria(api_client, h_gerente, categoria=categoria, filial=filial)
    url_pendente = f"/api/v1/auditorias/{pendente['id']}"
    corpo = {"contexto_apresentacao": "Encerrada.", "forcar_conclusao": True}
    assert (
        api_client.post(f"{url_pendente}/concluir", headers=h_gerente, json=corpo).status_code
        == 409
    )
    assert (
        api_client.post(f"{url_pendente}/concluir", headers=h_admin, json=corpo).status_code == 422
    )
    forcada = api_client.post(
        f"{url_pendente}/concluir",
        headers=h_admin,
        json={**corpo, "justificativa_forcada": "Unidade encerrada pela diretoria."},
    )
    assert forcada.status_code == 200
    assert forcada.json()["status"] == "CONCLUIDO"


def test_incluir_atividade_catalogo_nao_vinculada_no_detalhe(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    auditor = criar_usuario(db_session, codigo="AUD-CAT", username="aud.cat", role=Role.AUDITOR)
    categoria = criar_categoria(db_session, "Operação")
    tipo = garantir_tipo_negocio_geral(db_session)
    vinculada = criar_catalogo_atividade(db_session, tipo_negocio=tipo, titulo="No pacote")
    extra = criar_catalogo_atividade(db_session, tipo_negocio=tipo, titulo="Fora do pacote")
    filial = criar_filial(db_session, "Loja Teste")
    from app.repositories.filial_catalogo_repo import substituir_vinculos_filial_catalogo

    substituir_vinculos_filial_catalogo(
        db_session, filial_id=filial.id, catalogo_ids=[vinculada.id]
    )
    db_session.commit()

    h = headers_de(auditor, test_settings)
    auditoria = abrir_auditoria(api_client, h, categoria=categoria, filial=filial)
    base = f"/api/v1/auditorias/{auditoria['id']}"

    disponiveis = api_client.get(f"{base}/catalogo-nao-vinculado", headers=h)
    assert disponiveis.status_code == 200
    ids = [item["id"] for item in disponiveis.json()]
    assert extra.id in ids
    assert vinculada.id not in ids

    somente = api_client.post(
        f"{base}/atividades/catalogo",
        headers=h,
        json={"catalogo_atividade_id": extra.id, "perpetuar_na_unidade": False},
    )
    assert somente.status_code == 201
    corpo = somente.json()
    atividades = corpo["atividades"]
    assert isinstance(atividades, list)
    assert any(a["catalogo_atividade_id"] == extra.id for a in atividades)

    segundo = api_client.post(
        f"{base}/atividades/catalogo",
        headers=h,
        json={"catalogo_atividade_id": extra.id, "perpetuar_na_unidade": False},
    )
    assert segundo.status_code == 422
