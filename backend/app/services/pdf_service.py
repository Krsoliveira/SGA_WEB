from sqlalchemy.orm import Session

from app.models.base import utc_now
from app.models.entities import Usuario
from app.pdf.relatorio_pdf import AtividadePdf, RelatorioPdf, gerar_pdf_relatorio
from app.services.auditorias_service import carregar_auditoria_no_alcance


def emitir_pdf_auditoria(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
) -> tuple[bytes, str]:
    """Gera o PDF após conferir o alcance; devolve (conteúdo, nome do arquivo)."""
    auditoria, _ = carregar_auditoria_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    relatorio = RelatorioPdf(
        codigo_relatorio=auditoria.codigo_relatorio,
        status=str(auditoria.status),
        categoria=auditoria.categoria.nome,
        filial=auditoria.filial.nome,
        responsavel=auditoria.realizado_por.nome_completo,
        data_inicio=auditoria.data_inicio,
        data_final=auditoria.data_final,
        gerado_em=utc_now(),
        notas_revisao=auditoria.notas_revisao,
        contexto_apresentacao=auditoria.contexto_apresentacao,
        atividades=[
            AtividadePdf(
                descricao=atividade.atividade_desc,
                situacao=str(atividade.situacao),
                testes_realizados=atividade.testes_realizados,
                observacao_resumo=atividade.observacao_resumo,
                nao_conformidade=atividade.nao_conformidade,
                recomendacao=atividade.recomendacao,
            )
            for atividade in auditoria.atividades
        ],
    )
    return gerar_pdf_relatorio(relatorio), f"relatorio-{auditoria.codigo_relatorio}.pdf"

