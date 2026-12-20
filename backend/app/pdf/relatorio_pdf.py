"""Geração do relatório executivo de auditoria em PDF, stateless e com escape XML."""

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (
    Flowable,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

COR_PRIMARIA = colors.HexColor("#0F172A")
COR_TEXTO_SUAVE = colors.HexColor("#475569")
COR_BORDA = colors.HexColor("#CBD5E1")
COR_FUNDO_ROTULO = colors.HexColor("#F1F5F9")
COR_ZEBRA = colors.HexColor("#F8FAFC")
SEM_VALOR = "—"

MARGEM_HORIZONTAL = 14 * mm
MARGEM_SUPERIOR = 14 * mm
MARGEM_INFERIOR = 16 * mm
LARGURA_PAGINA, _ALTURA_PAGINA = landscape(A4)

_ROTULOS_STATUS: dict[str, str] = {
    "EM_ELABORACAO": "Em elaboração",
    "PENDENTE_REVISAO": "Pendente de revisão",
    "APROVADO": "Aprovado",
    "CONCLUIDO": "Concluído",
}

_ROTULOS_SITUACAO: dict[str, str] = {
    "PENDENTE": "Pendente",
    "SEM_IRREGULARIDADES": "Sem irreg.",
    "SEM_IRREGULARIDADES_COM_RESSALVA": "Com ressalva",
    "IRREGULARIDADE_LEVE": "Irreg. leve",
    "IRREGULARIDADE_GRAVE": "Irreg. grave",
    "FRAUDE": "Fraude",
}


@dataclass(frozen=True, slots=True)
class AtividadePdf:
    descricao: str
    situacao: str
    testes_realizados: str | None = None
    observacao_resumo: str | None = None
    nao_conformidade: str | None = None
    recomendacao: str | None = None
    extensao_exames: str | None = None
    criterio_amostragem: str | None = None
    periodo_abrangido: str | None = None
    periodo_inicio: date | None = None
    periodo_fim: date | None = None
    horas_gastas: Decimal | float | None = None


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
    filial_cidade_uf: str | None = None
    gestor_unidade: str | None = None
    centro_custo: str | None = None
    responsavel_cargo: str | None = None
    equipe_participante: list[str] = field(default_factory=list)
    texto_introdutorio: str | None = None
    sugestoes_orientacoes: str | None = None
    nota_final: Decimal | float | None = None
    plano_descricao_acoes: str | None = None
    plano_prazo_alvo: date | None = None
    plano_responsavel: str | None = None


def texto_seguro(valor: str | None) -> str:
    """Escapa XML/HTML do texto livre e preserva as quebras de linha como <br/>."""
    if not valor or not valor.strip():
        return SEM_VALOR
    escapado = escape(valor.strip(), {'"': "&quot;"})
    return escapado.replace("\r\n", "\n").replace("\n", "<br/>")


def _formatar_data(valor: date | None) -> str:
    return valor.strftime("%d/%m/%Y") if valor else SEM_VALOR


def _formatar_periodo_capa(data_inicio: date, data_final: date | None) -> str:
    return f"{_formatar_data(data_inicio)} a {_formatar_data(data_final)}"


def _formatar_nota_final(nota: Decimal | float | None) -> str:
    if nota is None:
        return SEM_VALOR
    return f"{float(nota):.1f} / 5,0".replace(".", ",")


def _formatar_periodo_atividade(atividade: AtividadePdf) -> str:
    if atividade.periodo_abrangido and atividade.periodo_abrangido.strip():
        base = atividade.periodo_abrangido.strip()
    elif atividade.periodo_inicio and atividade.periodo_fim:
        inicio = _formatar_data(atividade.periodo_inicio)
        fim = _formatar_data(atividade.periodo_fim)
        base = f"{inicio} a {fim}"
    elif atividade.periodo_inicio:
        base = f"A partir de {_formatar_data(atividade.periodo_inicio)}"
    elif atividade.periodo_fim:
        base = f"Até {_formatar_data(atividade.periodo_fim)}"
    else:
        base = SEM_VALOR

    if atividade.horas_gastas is not None:
        horas = f"{float(atividade.horas_gastas):.2f}".replace(".", ",")
        if base == SEM_VALOR:
            return f"{horas}h"
        return f"{base}\n({horas}h)"
    return base


def _formatar_unidade(relatorio: RelatorioPdf) -> str:
    if relatorio.filial_cidade_uf and relatorio.filial_cidade_uf.strip():
        return f"{relatorio.filial} ({relatorio.filial_cidade_uf.strip()})"
    return relatorio.filial


def _formatar_responsavel(relatorio: RelatorioPdf) -> str:
    if relatorio.responsavel_cargo and relatorio.responsavel_cargo.strip():
        return f"{relatorio.responsavel} — {relatorio.responsavel_cargo.strip()}"
    return relatorio.responsavel


def _formatar_equipe(equipe: list[str]) -> str:
    membros = [m.strip() for m in equipe if m and m.strip()]
    return ", ".join(membros) if membros else SEM_VALOR


def _estilos() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "titulo": ParagraphStyle(
            "TituloExecutivo",
            parent=base["Title"],
            textColor=COR_PRIMARIA,
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=20,
            spaceAfter=2,
        ),
        "subtitulo": ParagraphStyle(
            "SubtituloExecutivo",
            parent=base["Normal"],
            textColor=COR_TEXTO_SUAVE,
            fontSize=9,
            leading=12,
            alignment=TA_CENTER,
            spaceAfter=8,
        ),
        "secao": ParagraphStyle(
            "SecaoExecutiva",
            parent=base["Heading2"],
            textColor=COR_PRIMARIA,
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=14,
            spaceBefore=10,
            spaceAfter=4,
        ),
        "rotulo": ParagraphStyle(
            "RotuloCapa",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.5,
            leading=11,
            textColor=COR_PRIMARIA,
        ),
        "corpo": ParagraphStyle(
            "CorpoExecutivo",
            parent=base["Normal"],
            fontSize=9,
            leading=12,
            textColor=COR_PRIMARIA,
        ),
        "cabecalho_tabela": ParagraphStyle(
            "CabecalhoTabela",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=10,
            textColor=colors.white,
        ),
        "celula": ParagraphStyle(
            "CelulaTabela",
            parent=base["Normal"],
            fontSize=8,
            leading=10,
            textColor=COR_PRIMARIA,
        ),
        "celula_central": ParagraphStyle(
            "CelulaCentral",
            parent=base["Normal"],
            fontSize=8,
            leading=10,
            alignment=TA_CENTER,
            textColor=COR_PRIMARIA,
        ),
        "assinatura": ParagraphStyle(
            "Assinatura",
            parent=base["Normal"],
            fontSize=8.5,
            leading=11,
            alignment=TA_CENTER,
            textColor=COR_PRIMARIA,
        ),
    }


def _tabela_capa(relatorio: RelatorioPdf, estilos: dict[str, ParagraphStyle]) -> Table:
    status_legivel = _ROTULOS_STATUS.get(relatorio.status, relatorio.status)
    pares = [
        ("Relatório", relatorio.codigo_relatorio, "Situação", status_legivel),
        (
            "Categoria",
            relatorio.categoria,
            "Período",
            _formatar_periodo_capa(relatorio.data_inicio, relatorio.data_final),
        ),
        (
            "Unidade / Cidade-UF",
            _formatar_unidade(relatorio),
            "Nota Final (0–5)",
            _formatar_nota_final(relatorio.nota_final),
        ),
        (
            "Gestor da Unidade",
            relatorio.gestor_unidade,
            "Centro de Custo",
            relatorio.centro_custo,
        ),
        (
            "Auditor Responsável",
            _formatar_responsavel(relatorio),
            "Equipe Participante",
            _formatar_equipe(relatorio.equipe_participante),
        ),
    ]
    dados = [
        [
            Paragraph(texto_seguro(rotulo_esq), estilos["rotulo"]),
            Paragraph(texto_seguro(valor_esq), estilos["corpo"]),
            Paragraph(texto_seguro(rotulo_dir), estilos["rotulo"]),
            Paragraph(texto_seguro(valor_dir), estilos["corpo"]),
        ]
        for rotulo_esq, valor_esq, rotulo_dir, valor_dir in pares
    ]
    tabela = Table(dados, colWidths=[38 * mm, 96.5 * mm, 38 * mm, 96.5 * mm])
    tabela.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, COR_BORDA),
                ("BACKGROUND", (0, 0), (0, -1), COR_FUNDO_ROTULO),
                ("BACKGROUND", (2, 0), (2, -1), COR_FUNDO_ROTULO),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return tabela


def _tabela_resumo_testes(
    atividades: list[AtividadePdf],
    estilos: dict[str, ParagraphStyle],
) -> Table:
    cabecalho = [
        Paragraph(texto_seguro(titulo), estilos["cabecalho_tabela"])
        for titulo in (
            "Nº",
            "Atividade",
            "Testes realizados",
            "Extensão dos exames",
            "Critério de amostragem",
            "Período abrangido",
            "Sit.",
            "Observação / Resumo",
        )
    ]
    linhas: list[list[Paragraph]] = [cabecalho]
    for indice, atividade in enumerate(atividades, start=1):
        situacao_legivel = _ROTULOS_SITUACAO.get(atividade.situacao, atividade.situacao)
        linhas.append(
            [
                Paragraph(str(indice), estilos["celula_central"]),
                Paragraph(texto_seguro(atividade.descricao), estilos["celula"]),
                Paragraph(texto_seguro(atividade.testes_realizados), estilos["celula"]),
                Paragraph(texto_seguro(atividade.extensao_exames), estilos["celula"]),
                Paragraph(texto_seguro(atividade.criterio_amostragem), estilos["celula"]),
                Paragraph(texto_seguro(_formatar_periodo_atividade(atividade)), estilos["celula"]),
                Paragraph(texto_seguro(situacao_legivel), estilos["celula_central"]),
                Paragraph(texto_seguro(atividade.observacao_resumo), estilos["celula"]),
            ]
        )

    tabela = Table(
        linhas,
        colWidths=[
            10 * mm,
            36 * mm,
            48 * mm,
            34 * mm,
            36 * mm,
            27 * mm,
            22 * mm,
            56 * mm,
        ],
        repeatRows=1,
    )
    comandos: list[tuple[Any, ...]] = [
        ("BACKGROUND", (0, 0), (-1, 0), COR_PRIMARIA),
        ("GRID", (0, 0), (-1, -1), 0.5, COR_BORDA),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    for linha_idx in range(2, len(linhas), 2):
        comandos.append(("BACKGROUND", (0, linha_idx), (-1, linha_idx), COR_ZEBRA))
    tabela.setStyle(TableStyle(comandos))
    return tabela


def _secao_nao_conformidades(
    atividades: list[AtividadePdf],
    estilos: dict[str, ParagraphStyle],
) -> list[Flowable]:
    itens = [
        (indice, atividade)
        for indice, atividade in enumerate(atividades, start=1)
        if (atividade.nao_conformidade and atividade.nao_conformidade.strip())
        or (atividade.recomendacao and atividade.recomendacao.strip())
    ]
    if not itens:
        return []

    cabecalho = [
        Paragraph(texto_seguro(titulo), estilos["cabecalho_tabela"])
        for titulo in ("Nº", "Atividade", "Situação", "Não Conformidade", "Recomendação")
    ]
    linhas: list[list[Paragraph]] = [cabecalho]
    for indice, atividade in itens:
        situacao_legivel = _ROTULOS_SITUACAO.get(atividade.situacao, atividade.situacao)
        linhas.append(
            [
                Paragraph(str(indice), estilos["celula_central"]),
                Paragraph(texto_seguro(atividade.descricao), estilos["celula"]),
                Paragraph(texto_seguro(situacao_legivel), estilos["celula_central"]),
                Paragraph(texto_seguro(atividade.nao_conformidade), estilos["celula"]),
                Paragraph(texto_seguro(atividade.recomendacao), estilos["celula"]),
            ]
        )

    tabela = Table(
        linhas,
        colWidths=[10 * mm, 45 * mm, 24 * mm, 95 * mm, 95 * mm],
        repeatRows=1,
    )
    comandos: list[tuple[Any, ...]] = [
        ("BACKGROUND", (0, 0), (-1, 0), COR_PRIMARIA),
        ("GRID", (0, 0), (-1, -1), 0.5, COR_BORDA),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    for linha_idx in range(2, len(linhas), 2):
        comandos.append(("BACKGROUND", (0, linha_idx), (-1, linha_idx), COR_ZEBRA))
    tabela.setStyle(TableStyle(comandos))

    return [
        Paragraph("Não Conformidades e Recomendações", estilos["secao"]),
        tabela,
    ]


def _tabela_plano_acao(relatorio: RelatorioPdf, estilos: dict[str, ParagraphStyle]) -> Table:
    linhas = [
        ("Responsável", relatorio.plano_responsavel),
        ("Prazo Alvo", _formatar_data(relatorio.plano_prazo_alvo)),
        ("Descrição das Ações", relatorio.plano_descricao_acoes),
    ]
    dados = [
        [
            Paragraph(texto_seguro(rotulo), estilos["rotulo"]),
            Paragraph(texto_seguro(valor), estilos["corpo"]),
        ]
        for rotulo, valor in linhas
    ]
    tabela = Table(dados, colWidths=[45 * mm, 224 * mm])
    tabela.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, COR_BORDA),
                ("BACKGROUND", (0, 0), (0, -1), COR_FUNDO_ROTULO),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return tabela


def _bloco_assinatura(relatorio: RelatorioPdf, estilos: dict[str, ParagraphStyle]) -> Flowable:
    auditor_cargo = (
        relatorio.responsavel_cargo.strip()
        if relatorio.responsavel_cargo and relatorio.responsavel_cargo.strip()
        else "Auditor Responsável"
    )
    gestor_nome = (
        relatorio.gestor_unidade.strip()
        if relatorio.gestor_unidade and relatorio.gestor_unidade.strip()
        else "Gestor da Unidade"
    )
    dados = [
        [
            Paragraph(
                f"____________________________________________<br/>"
                f"<b>{texto_seguro(relatorio.responsavel)}</b><br/>"
                f"{texto_seguro(auditor_cargo)}",
                estilos["assinatura"],
            ),
            Paragraph(
                f"____________________________________________<br/>"
                f"<b>{texto_seguro(gestor_nome)}</b><br/>"
                f"Ciente — {texto_seguro(relatorio.filial)}",
                estilos["assinatura"],
            ),
        ]
    ]
    tabela = Table(dados, colWidths=[134.5 * mm, 134.5 * mm])
    tabela.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 16),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return KeepTogether([Spacer(1, 8 * mm), tabela])


def subtitulo_relatorio(codigo_relatorio: str) -> str:
    """Retorna o subtítulo institucional exibido no cabeçalho do PDF executivo."""
    return f"Sistema de Gestão de Auditorias | Código {texto_seguro(codigo_relatorio)}"


def gerar_pdf_relatorio(relatorio: RelatorioPdf) -> bytes:
    """Renderiza o relatório executivo em memória; todo o estado vive nas variáveis locais."""
    estilos = _estilos()
    buffer = BytesIO()
    rodape = f"Relatório {relatorio.codigo_relatorio} — gerado em " + relatorio.gerado_em.strftime(
        "%d/%m/%Y %H:%M UTC"
    )

    def _desenhar_rodape(canvas: Canvas, _doc: Any) -> None:
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.grey)
        canvas.drawString(MARGEM_HORIZONTAL, 8 * mm, rodape)
        canvas.drawRightString(
            LARGURA_PAGINA - MARGEM_HORIZONTAL,
            8 * mm,
            f"Página {canvas.getPageNumber()}",
        )
        canvas.restoreState()

    documento = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=MARGEM_HORIZONTAL,
        rightMargin=MARGEM_HORIZONTAL,
        topMargin=MARGEM_SUPERIOR,
        bottomMargin=MARGEM_INFERIOR,
        title=f"Relatório de Auditoria {relatorio.codigo_relatorio}",
    )

    elementos: list[Flowable] = [
        Paragraph("Relatório Executivo de Auditoria", estilos["titulo"]),
        Paragraph(
            subtitulo_relatorio(relatorio.codigo_relatorio),
            estilos["subtitulo"],
        ),
        _tabela_capa(relatorio, estilos),
        Paragraph("Texto Introdutório", estilos["secao"]),
        Paragraph(texto_seguro(relatorio.texto_introdutorio), estilos["corpo"]),
        Paragraph("RESUMO DOS TESTES REALIZADOS", estilos["secao"]),
    ]

    if not relatorio.atividades:
        elementos.append(Paragraph("Nenhuma atividade registrada.", estilos["corpo"]))
    else:
        elementos.append(_tabela_resumo_testes(relatorio.atividades, estilos))

    elementos.extend(_secao_nao_conformidades(relatorio.atividades, estilos))

    elementos.append(Paragraph("Sugestões e Orientações", estilos["secao"]))
    elementos.append(Paragraph(texto_seguro(relatorio.sugestoes_orientacoes), estilos["corpo"]))

    elementos.append(Paragraph("Plano de Ação", estilos["secao"]))
    elementos.append(_tabela_plano_acao(relatorio, estilos))

    elementos.append(Paragraph("Notas de Revisão", estilos["secao"]))
    elementos.append(Paragraph(texto_seguro(relatorio.notas_revisao), estilos["corpo"]))

    elementos.append(Paragraph("Contexto da Apresentação Final", estilos["secao"]))
    elementos.append(Paragraph(texto_seguro(relatorio.contexto_apresentacao), estilos["corpo"]))

    elementos.append(_bloco_assinatura(relatorio, estilos))

    documento.build(elementos, onFirstPage=_desenhar_rodape, onLaterPages=_desenhar_rodape)
    return buffer.getvalue()
