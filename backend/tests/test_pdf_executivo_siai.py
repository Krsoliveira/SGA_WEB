from datetime import UTC, date, datetime
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.domain.enums import Role
from app.pdf.relatorio_pdf import (
    AtividadePdf,
    RelatorioPdf,
    gerar_pdf_relatorio,
    subtitulo_relatorio,
    texto_seguro,
)
from tests.helpers import (
    abrir_auditoria,
    criar_categoria,
    criar_filial,
    criar_usuario,
    headers_de,
)

CARACTERES_ESPECIAIS = 'Teste <tag> & "aspas" > fechamento'


def test_texto_seguro_escapa_todos_caracteres_especiais_xml() -> None:
    resultado = texto_seguro('A < B > C & "D"')
    assert resultado == "A &lt; B &gt; C &amp; &quot;D&quot;"


def test_subtitulo_relatorio_nao_contem_sigla_interna() -> None:
    subtitulo = subtitulo_relatorio("2026.0101")
    assert subtitulo == "Sistema de Gestão de Auditorias | Código 2026.0101"
    assert "SIAI" not in subtitulo


def test_gerar_pdf_relatorio_siai_completo_paisagem_e_escape_xml() -> None:
    relatorio = RelatorioPdf(
        codigo_relatorio="2026.0101",
        status="CONCLUIDO",
        categoria=f"Operações & Controles {CARACTERES_ESPECIAIS}",
        filial=f"Unidade Sul {CARACTERES_ESPECIAIS}",
        filial_cidade_uf="Curitiba/PR",
        gestor_unidade='Sr. Carlos <Diretor> & "Gestor"',
        centro_custo="CC-4020-SUL",
        responsavel="Ana Paula Auditora",
        responsavel_cargo="Auditora Interna Sênior",
        equipe_participante=[
            "Bruno Silva (Auditor Pleno)",
            'Carla <Apoio> & "Revisão"',
        ],
        data_inicio=date(2026, 4, 1),
        data_final=date(2026, 4, 15),
        gerado_em=datetime(2026, 4, 20, 14, 30, tzinfo=UTC),
        texto_introdutorio=f"Escopo executivo da auditoria.\n{CARACTERES_ESPECIAIS}",
        sugestoes_orientacoes=f"Reforçar segregação de funções.\n{CARACTERES_ESPECIAIS}",
        nota_final=Decimal("4.2"),
        plano_descricao_acoes='Implementar dupla conferência <D+1> & "registro".',
        plano_prazo_alvo=date(2026, 6, 30),
        plano_responsavel="Gerência Operacional",
        notas_revisao=f"Revisado sem ressalvas técnicas {CARACTERES_ESPECIAIS}",
        contexto_apresentacao=f"Apresentado à diretoria executiva {CARACTERES_ESPECIAIS}",
        atividades=[
            AtividadePdf(
                descricao=f"Conferência de Caixa {CARACTERES_ESPECIAIS}",
                situacao="IRREGULARIDADE_LEVE",
                testes_realizados='Contagem física & conciliação <ERP> "mensal"',
                extensao_exames="100% dos caixas operacionais",
                criterio_amostragem="Movimentações acima de R$ 500,00",
                periodo_abrangido="Jan/2026 a Mar/2026",
                horas_gastas=Decimal("4.50"),
                observacao_resumo=f"Divergência pontual {CARACTERES_ESPECIAIS}",
                nao_conformidade='Falta de assinatura em <3> fechamentos & "recibos"',
                recomendacao="Exigir dupla assinatura diária no fechamento.",
            ),
            AtividadePdf(
                descricao="Controle de Estoque",
                situacao="SEM_IRREGULARIDADES",
                testes_realizados="Inventário rotativo",
                extensao_exames="Curva A",
                criterio_amostragem="Amostra aleatória de 30 itens",
                periodo_inicio=date(2026, 1, 1),
                periodo_fim=date(2026, 3, 31),
                horas_gastas=Decimal("2.00"),
                observacao_resumo="Sem divergências.",
            ),
            AtividadePdf(
                descricao="Tesouraria — A partir de data",
                situacao="SEM_IRREGULARIDADES_COM_RESSALVA",
                periodo_inicio=date(2026, 2, 1),
                observacao_resumo="Ajuste documental pendente.",
                recomendacao="Padronizar arquivo físico.",
            ),
            AtividadePdf(
                descricao="Faturamento — Até data",
                situacao="PENDENTE",
                periodo_fim=date(2026, 3, 15),
            ),
            AtividadePdf(
                descricao="Apoio administrativo — Apenas horas",
                situacao="SEM_IRREGULARIDADES",
                horas_gastas=Decimal("1.25"),
            ),
        ],
    )

    conteudo = gerar_pdf_relatorio(relatorio)
    assert conteudo.startswith(b"%PDF-")
    # landscape(A4) possui MediaBox [0 0 841.8898 595.2756] (largura > altura)
    assert b"841.889" in conteudo
    assert b"595.275" in conteudo


def test_gerar_pdf_relatorio_sem_nao_conformidades_e_sem_opcionais_siai() -> None:
    relatorio = RelatorioPdf(
        codigo_relatorio="2026.0102",
        status="EM_ELABORACAO",
        categoria="Administrativo",
        filial="Filial Centro",
        responsavel="Auditor Base",
        data_inicio=date(2026, 5, 1),
        data_final=None,
        gerado_em=datetime(2026, 5, 2, 10, 0, tzinfo=UTC),
        atividades=[
            AtividadePdf(
                descricao="Verificação de documentos",
                situacao="SEM_IRREGULARIDADES",
            )
        ],
    )

    conteudo = gerar_pdf_relatorio(relatorio)
    assert conteudo.startswith(b"%PDF-")


def test_endpoint_pdf_siai_completo_com_headers_seguros_e_escape(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    auditor = criar_usuario(db_session, codigo="AUD-SIAI1", username="aud.siai1", role=Role.AUDITOR)
    auditor.cargo_funcional = "Auditor Sênior"
    colab_com_cargo = criar_usuario(
        db_session, codigo="COL-SIAI1", username="col.siai1", role=Role.AUDITOR
    )
    colab_com_cargo.cargo_funcional = "Analista de Auditoria"
    colab_sem_cargo = criar_usuario(
        db_session, codigo="COL-SIAI2", username="col.siai2", role=Role.AUDITOR
    )
    gestor = criar_usuario(
        db_session,
        codigo="MGR-SIAI1",
        username="mgr.siai1",
        role=Role.MANAGER,
    )
    auditor.gerente_id = gestor.id

    categoria = criar_categoria(db_session, "Auditoria Operacional & Riscos")
    filial = criar_filial(db_session, 'Filial "Alpha" <Sede>')
    filial.uf = "PR"
    filial.gestor_tratamento = "Sra."
    filial.gestor_nome = 'Maria <Gestora> & "Silva"'
    filial.centro_custo = "CC-9001"
    db_session.commit()

    headers_auditor = headers_de(auditor, test_settings)
    headers_gestor = headers_de(gestor, test_settings)

    auditoria = abrir_auditoria(
        api_client,
        headers_auditor,
        categoria=categoria,
        filial=filial,
        data_inicio="2026-05-01",
    )
    auditoria_id = auditoria["id"]
    base = f"/api/v1/auditorias/{auditoria_id}"

    # Atualiza textos executivos, data_final e equipe participante
    resp_patch = api_client.patch(
        base,
        headers=headers_auditor,
        json={
            "data_final": "2026-05-10",
            "texto_introdutorio": f"Introdução do relatório {CARACTERES_ESPECIAIS}",
            "sugestoes_orientacoes": f"Sugestões estratégicas {CARACTERES_ESPECIAIS}",
            "equipe_participante_ids": [colab_com_cargo.id, colab_sem_cargo.id],
        },
    )
    assert resp_patch.status_code == 200, resp_patch.text

    # Atualiza todas as atividades existentes com campos SIAI
    atividades = resp_patch.json()["atividades"]
    assert isinstance(atividades, list)
    for atividade in atividades:
        resp_atv = api_client.patch(
            f"{base}/atividades/{atividade['id']}",
            headers=headers_auditor,
            json={
                "situacao": "IRREGULARIDADE_LEVE",
                "testes_realizados": 'Teste <1> & "validação"',
                "extensao_exames": "100% da carteira ativa",
                "criterio_amostragem": "Amostra estratificada > R$ 1.000",
                "periodo_abrangido": "Jan/2026 a Abr/2026",
                "horas_gastas": "3.75",
                "observacao_resumo": f"Resumo técnico {CARACTERES_ESPECIAIS}",
                "nao_conformidade": 'Ausência de registro <obrigatório> & "assinatura"',
                "recomendacao": "Implantar checklist digital assinado.",
            },
        )
        assert resp_atv.status_code == 200, resp_atv.text

    # Atualiza plano de ação
    resp_plano = api_client.put(
        f"{base}/plano-acao",
        headers=headers_auditor,
        json={
            "descricao_acoes": 'Treinar equipe & revisar <norma> "interna"',
            "prazo_alvo": "2026-07-15",
            "responsavel": "Coordenação Regional",
        },
    )
    assert resp_plano.status_code == 200, resp_plano.text

    # Submete, aprova e conclui para preencher nota_final e contexto_apresentacao
    assert api_client.post(f"{base}/submeter", headers=headers_auditor).status_code == 200
    assert api_client.post(f"{base}/aprovar", headers=headers_gestor).status_code == 200
    resp_concluir = api_client.post(
        f"{base}/concluir",
        headers=headers_auditor,
        json={
            "contexto_apresentacao": (
                f"Reunião de encerramento com diretoria {CARACTERES_ESPECIAIS}"
            ),
        },
    )
    assert resp_concluir.status_code == 200, resp_concluir.text

    # Emite o PDF executivo via endpoint HTTP
    resposta = api_client.get(f"{base}/pdf", headers=headers_auditor)
    assert resposta.status_code == 200
    assert resposta.headers["content-type"] == "application/pdf"
    assert resposta.headers["content-disposition"] == (
        f'attachment; filename="relatorio-{auditoria["codigo_relatorio"]}.pdf"'
    )
    assert resposta.headers["x-content-type-options"] == "nosniff"
    assert resposta.content.startswith(b"%PDF-")
    assert b"841.889" in resposta.content
    assert b"595.275" in resposta.content
