"""Geração do relatório de auditoria em PDF, sem estado global e com escape XML."""

from dataclasses import dataclass, field
from datetime import date, datetime
from io import BytesIO
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

COR_PRIMARIA = colors.HexColor("#0F172A")
COR_BORDA = colors.HexColor("#CBD5E1")
SEM_VALOR = "—"


@dataclass(frozen=True, slots=True)
class AtividadePdf:
    descricao: str
    situacao: str
    testes_realizados: str | None = None
    observacao_resumo: str | None = None
    nao_conformidade: str | None = None
    recomendacao: str | None = None


@dataclass(frozen=True, slots=True)
class RelatorioPdf:
    codigo_relatorio: str
    status: str
    categoria: str
    filial: str
    responsavel: str
    data_inicio: date
    data_final: date | None
    gerado_em: datetime
    notas_revisao: str | None = None
    contexto_apresentacao: str | None = None
    atividades: list[AtividadePdf] = field(default_factory=list)


def texto_seguro(valor: str | None) -> str:
    """Escapa XML/HTML do texto livre e preserva as quebras de linha como <br/>."""
    if not valor or not valor.strip():
        return SEM_VALOR
    return escape(valor.strip()).replace("\r\n", "\n").replace("\n", "<br/>")


def _formatar_data(valor: date | None) -> str:
    return valor.strftime("%d/%m/%Y") if valor else SEM_VALOR


def _estilos() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "titulo": ParagraphStyle(
            "Titulo", parent=base["Title"], textColor=COR_PRIMARIA, fontSize=18, spaceAfter=6
        ),
        "secao": ParagraphStyle(
            "Secao",
            parent=base["Heading2"],
            textColor=COR_PRIMARIA,
            fontSize=12,
            spaceBefore=12,
            spaceAfter=4,
        ),
        "rotulo": ParagraphStyle("Rotulo", parent=base["Normal"], fontName="Helvetica-Bold"),
        "corpo": ParagraphStyle("Corpo", parent=base["Normal"], fontSize=10, leading=13),
    }


def _tabela_metadados(relatorio: RelatorioPdf, estilos: dict[str, ParagraphStyle]) -> Table:
    linhas = [
        ("Relatório", relatorio.codigo_relatorio),
        ("Situação", relatorio.status),
        ("Categoria", relatorio.categoria),
        ("Filial", relatorio.filial),
        ("Auditor responsável", relatorio.responsavel),
        ("Início", _formatar_data(relatorio.data_inicio)),
        ("Conclusão", _formatar_data(relatorio.data_final)),
    ]
    dados = [
        [
            Paragraph(texto_seguro(rotulo), estilos["rotulo"]),
            Paragraph(texto_seguro(valor), estilos["corpo"]),
        ]
        for rotulo, valor in linhas
    ]
    tabela = Table(dados, colWidths=[45 * mm, 125 * mm])
    tabela.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, COR_BORDA),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return tabela


def _bloco_atividade(
    indice: int,
    atividade: AtividadePdf,
    estilos: dict[str, ParagraphStyle],
) -> list[Paragraph | Spacer | Table]:
    campos = [
        ("Situação", atividade.situacao),
        ("Testes realizados", atividade.testes_realizados),
        ("Observação", atividade.observacao_resumo),
        ("Não conformidade", atividade.nao_conformidade),
        ("Recomendação", atividade.recomendacao),
    ]
    dados = [
        [
            Paragraph(texto_seguro(rotulo), estilos["rotulo"]),
            Paragraph(texto_seguro(valor), estilos["corpo"]),
        ]
        for rotulo, valor in campos
    ]
    tabela = Table(dados, colWidths=[40 * mm, 130 * mm])
    tabela.setStyle(
        TableStyle(
            [("GRID", (0, 0), (-1, -1), 0.5, COR_BORDA), ("VALIGN", (0, 0), (-1, -1), "TOP")]
        )
    )
    titulo = Paragraph(f"{indice}. {texto_seguro(atividade.descricao)}", estilos["secao"])
    return [titulo, tabela, Spacer(1, 4 * mm)]


def gerar_pdf_relatorio(relatorio: RelatorioPdf) -> bytes:
    """Renderiza o relatório em memória; todo o estado vive nas variáveis locais da chamada."""
    estilos = _estilos()
    buffer = BytesIO()
    rodape = f"Relatório {relatorio.codigo_relatorio} — gerado em " + relatorio.gerado_em.strftime(
        "%d/%m/%Y %H:%M UTC"
    )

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
        title=f"Relatório de Auditoria {relatorio.codigo_relatorio}",
    )

    elementos: list[Paragraph | Spacer | Table] = [
        Paragraph("Relatório de Auditoria", estilos["titulo"]),
        _tabela_metadados(relatorio, estilos),
        Paragraph("Atividades auditadas", estilos["secao"]),
    ]
    if not relatorio.atividades:
        elementos.append(Paragraph("Nenhuma atividade registrada.", estilos["corpo"]))
    for indice, atividade in enumerate(relatorio.atividades, start=1):
        elementos.extend(_bloco_atividade(indice, atividade, estilos))

    elementos.append(Paragraph("Notas de revisão", estilos["secao"]))
    elementos.append(Paragraph(texto_seguro(relatorio.notas_revisao), estilos["corpo"]))
    elementos.append(Paragraph("Contexto da apresentação final", estilos["secao"]))
    elementos.append(Paragraph(texto_seguro(relatorio.contexto_apresentacao), estilos["corpo"]))

    documento.build(elementos, onFirstPage=_desenhar_rodape, onLaterPages=_desenhar_rodape)
    return buffer.getvalue()
