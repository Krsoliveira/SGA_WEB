from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.domain.enums import Role
from app.pdf.relatorio_pdf import AtividadePdf, RelatorioPdf, gerar_pdf_relatorio, texto_seguro
from tests.helpers import (
    abrir_auditoria,
    criar_categoria,
    criar_filial,
    criar_usuario,
    headers_de,
)

TEXTO_HOSTIL = "</para><para><b>negrito &amp; <script>alert(1)</script> <unclosed"


def _relatorio(codigo: str, *, atividades: int = 1, hostil: bool = False) -> RelatorioPdf:
    texto = TEXTO_HOSTIL if hostil else "Texto regular de auditoria."
    return RelatorioPdf(
        codigo_relatorio=codigo,
        status="CONCLUIDO",
        categoria=texto,
        filial=texto,
        responsavel=texto,
        data_inicio=date(2026, 5, 10),
        data_final=None,
        gerado_em=datetime(2026, 5, 20, 12, 0, tzinfo=UTC),
        notas_revisao=texto,
        contexto_apresentacao=texto,
        atividades=[
            AtividadePdf(
                descricao=f"{texto} {indice}",
                situacao="IRREGULARIDADE_LEVE",
                testes_realizados=f"{texto}\nsegunda linha\r\nterceira linha",
                observacao_resumo=texto,
                nao_conformidade=texto,
                recomendacao=None,
            )
            for indice in range(atividades)
        ],
    )


def test_texto_seguro_escapa_marcacao_e_preserva_quebras_de_linha() -> None:
    assert texto_seguro("<b>&</b>") == "&lt;b&gt;&amp;&lt;/b&gt;"
    assert texto_seguro("linha 1\nlinha 2\r\nlinha 3") == "linha 1<br/>linha 2<br/>linha 3"
    assert texto_seguro(None) == "—"
    assert texto_seguro("   ") == "—"


def test_pdf_com_texto_hostil_vazio_e_varias_paginas_e_valido() -> None:
    assert gerar_pdf_relatorio(_relatorio("2026.0001", hostil=True)).startswith(b"%PDF-")
    assert gerar_pdf_relatorio(_relatorio("2026.0002", atividades=0)).startswith(b"%PDF-")
    longo = gerar_pdf_relatorio(_relatorio("2026.0003", atividades=60))
    assert longo.startswith(b"%PDF-")
    assert longo.count(b"/Type /Page\n") + longo.count(b"/Type /Page ") >= 2


def test_geracao_concorrente_nao_compartilha_estado_entre_relatorios() -> None:
    relatorios = [
        _relatorio(f"2026.{n:04d}", atividades=n % 5, hostil=n % 2 == 0) for n in range(24)
    ]
    with ThreadPoolExecutor(max_workers=8) as pool:
        resultados = list(pool.map(gerar_pdf_relatorio, relatorios))
    assert all(pdf.startswith(b"%PDF-") for pdf in resultados)
    assert len(set(resultados)) > 1


def test_endpoint_de_pdf_autoriza_por_objeto_e_entrega_anexo_seguro(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    auditor_a = criar_usuario(db_session, codigo="AUD-H1", username="aud.h1", role=Role.AUDITOR)
    auditor_b = criar_usuario(db_session, codigo="AUD-H2", username="aud.h2", role=Role.AUDITOR)
    admin = criar_usuario(db_session, codigo="ADM-H1", username="adm.h1", role=Role.ADMIN)
    categoria = criar_categoria(db_session, "Caixa")
    filial = criar_filial(db_session, "Matriz")
    h_a = headers_de(auditor_a, test_settings)
    auditoria = abrir_auditoria(api_client, h_a, categoria=categoria, filial=filial)
    base = f"/api/v1/auditorias/{auditoria['id']}"
    criada = api_client.post(
        f"{base}/atividades",
        headers=h_a,
        json={
            "atividade_desc": TEXTO_HOSTIL,
            "testes_realizados": "<img src=x onerror=alert(1)>",
            "situacao": "SEM_IRREGULARIDADES",
        },
    )
    assert criada.status_code == 201

    resposta = api_client.get(f"{base}/pdf", headers=h_a)
    assert resposta.status_code == 200
    assert resposta.headers["content-type"] == "application/pdf"
    assert resposta.headers["x-content-type-options"] == "nosniff"
    assert resposta.headers["content-disposition"] == (
        f'attachment; filename="relatorio-{auditoria["codigo_relatorio"]}.pdf"'
    )
    assert resposta.content.startswith(b"%PDF-")

    assert (
        api_client.get(f"{base}/pdf", headers=headers_de(auditor_b, test_settings)).status_code
        == 403
    )
    assert api_client.get(f"{base}/pdf").status_code == 401
    assert (
        api_client.get(f"{base}/pdf", headers=headers_de(admin, test_settings)).status_code == 200
    )
    assert (
        api_client.get(
            "/api/v1/auditorias/99999/pdf", headers=headers_de(admin, test_settings)
        ).status_code
        == 404
    )
