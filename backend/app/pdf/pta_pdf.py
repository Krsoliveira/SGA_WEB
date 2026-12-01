"""Geração da ficha PTA001 (Programa de Trabalho de Auditoria) em PDF com escape XML."""

from io import BytesIO
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models.entities import CatalogoAtividadePadrao

COR_PRIMARIA = colors.HexColor("#0F172A")
COR_BORDA = colors.HexColor("#CBD5E1")
SEM_VALOR = "—"


def texto_seguro(valor: str | None) -> str:
    """Escapa caracteres XML/HTML do texto livre e preserva quebras de linha como <br/>."""
    if not valor or not valor.strip():
        return SEM_VALOR
    return escape(valor.strip()).replace("\r\n", "\n").replace("\n", "<br/>")


def _estilos() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "titulo": ParagraphStyle(
            "TituloPta",
            parent=base["Title"],
            textColor=COR_PRIMARIA,
            fontSize=16,
            spaceAfter=6,
        ),
        "secao": ParagraphStyle(
            "SecaoPta",
            parent=base["Heading2"],
            textColor=COR_PRIMARIA,
            fontSize=12,
            spaceBefore=12,
            spaceAfter=4,
        ),
        "rotulo": ParagraphStyle("RotuloPta", parent=base["Normal"], fontName="Helvetica-Bold"),
        "corpo": ParagraphStyle("CorpoPta", parent=base["Normal"], fontSize=10, leading=13),
    }


def _tabela_pares(
    linhas: list[tuple[str, str | None]],
    estilos: dict[str, ParagraphStyle],
    largura_rotulo: float = 48 * mm,
    largura_valor: float = 122 * mm,
) -> Table:
    dados = [
        [
            Paragraph(texto_seguro(rotulo), estilos["rotulo"]),
            Paragraph(texto_seguro(valor), estilos["corpo"]),
        ]
        for rotulo, valor in linhas
    ]
    tabela = Table(dados, colWidths=[largura_rotulo, largura_valor])
    tabela.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, COR_BORDA),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return tabela


def gerar_pdf_pta(item: CatalogoAtividadePadrao, tipo_negocio_nome: str) -> bytes:
    """Renderiza a ficha PTA001 em memória; todo o estado vive nas variáveis locais da chamada."""
    estilos = _estilos()
    buffer = BytesIO()
    rodape = f"PTA001 — Item #{item.id} — v{item.versao} — UUID {item.uuid}"

    def _desenhar_rodape(canvas: Canvas, _doc: Any) -> None:
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.grey)
        canvas.drawString(20 * mm, 10 * mm, rodape)
        canvas.drawRightString(190 * mm, 10 * mm, f"Página {canvas.getPageNumber()}")
        canvas.restoreState()

    documento = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=f"PTA001 — {item.titulo} (v{item.versao})",
    )

    metadados: list[tuple[str, str | None]] = [
        ("Título", item.titulo),
        ("UUID", str(item.uuid)),
        ("Versão", f"v{item.versao}"),
        ("Tipo de Negócio", tipo_negocio_nome),
        ("Peso", str(item.peso)),
    ]

    especificacao: list[tuple[str, str | None]] = [
        ("Descrição", item.descricao),
        ("Objetivo", item.objetivo),
        ("Risco", item.risco),
        ("Norma", item.norma),
        ("Sistema", item.sistema),
        ("Passo a Passo", item.passo_a_passo),
    ]

    textos_modelo: list[tuple[str, str | None]] = [
        ("Testes realizados", item.teste_modelo),
        ("Extensão dos exames", item.extensao_modelo),
        ("Critério de amostragem", item.criterio_modelo),
        ("Observação modelo", item.observacao_modelo),
    ]

    elementos: list[Paragraph | Spacer | Table] = [
        Paragraph("PTA001 — Programa de Trabalho de Auditoria", estilos["titulo"]),
        _tabela_pares(metadados, estilos),
        Spacer(1, 4 * mm),
        Paragraph("Especificação do Programa de Trabalho", estilos["secao"]),
        _tabela_pares(especificacao, estilos),
        Spacer(1, 4 * mm),
        Paragraph("Textos-Modelo", estilos["secao"]),
        _tabela_pares(textos_modelo, estilos),
    ]

    documento.build(elementos, onFirstPage=_desenhar_rodape, onLaterPages=_desenhar_rodape)
    return buffer.getvalue()
