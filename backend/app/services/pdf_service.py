from sqlalchemy.orm import Session

from app.models.base import utc_now
from app.models.entities import Filial, Usuario
from app.pdf.relatorio_pdf import AtividadePdf, RelatorioPdf, gerar_pdf_relatorio
from app.services.auditorias_service import carregar_auditoria_no_alcance


def _formatar_cidade_uf(filial: Filial) -> str:
    if filial.uf and filial.uf.strip():
        return f"{filial.cidade}/{filial.uf.strip()}"
    return filial.cidade


def _formatar_gestor_unidade(filial: Filial) -> str | None:
    nome = filial.gestor_nome.strip() if filial.gestor_nome else ""
    if not nome:
        return None
    tratamento = filial.gestor_tratamento.strip() if filial.gestor_tratamento else ""
    return f"{tratamento} {nome}" if tratamento else nome


def _formatar_membro_equipe(usuario: Usuario) -> str:
    cargo = usuario.cargo_funcional.strip() if usuario.cargo_funcional else ""
    if cargo:
        return f"{usuario.nome_completo} ({cargo})"
    return usuario.nome_completo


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
        filial_cidade_uf=_formatar_cidade_uf(auditoria.filial),
        gestor_unidade=_formatar_gestor_unidade(auditoria.filial),
        centro_custo=auditoria.filial.centro_custo,
        responsavel=auditoria.realizado_por.nome_completo,
        responsavel_cargo=auditoria.realizado_por.cargo_funcional,
        equipe_participante=[
            _formatar_membro_equipe(vinculo.usuario) for vinculo in auditoria.vinculos_equipe
        ],
        data_inicio=auditoria.data_inicio,
        data_final=auditoria.data_final,
        gerado_em=utc_now(),
        texto_introdutorio=auditoria.texto_introdutorio,
        sugestoes_orientacoes=auditoria.sugestoes_orientacoes,
        nota_final=auditoria.nota_final,
        plano_descricao_acoes=auditoria.plano_descricao_acoes,
        plano_prazo_alvo=auditoria.plano_prazo_alvo,
        plano_responsavel=auditoria.plano_responsavel,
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
                extensao_exames=atividade.extensao_exames,
                criterio_amostragem=atividade.criterio_amostragem,
                periodo_abrangido=atividade.periodo_abrangido,
                periodo_inicio=atividade.periodo_inicio,
                periodo_fim=atividade.periodo_fim,
                horas_gastas=atividade.horas_gastas,
            )
            for atividade in auditoria.atividades
        ],
    )
    return gerar_pdf_relatorio(relatorio), f"relatorio-{auditoria.codigo_relatorio}.pdf"
