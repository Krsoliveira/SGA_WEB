from typing import Any

from sqlalchemy.orm import Session

from app.domain.enums import StatusAuditoria
from app.domain.policies import (
    validar_transicao_aprovacao,
    validar_transicao_conclusao,
    validar_transicao_rejeicao,
    validar_transicao_submissao,
)
from app.models.base import utc_now
from app.models.entities import Auditoria, Usuario
from app.repositories.trilha_repo import registrar_trilha_auditoria
from app.schemas.auditorias import (
    AprovarAuditoriaRequest,
    ConcluirAuditoriaRequest,
    RejeitarAuditoriaRequest,
)
from app.services.auditorias.alcance import (
    carregar_auditoria_no_alcance,
    recarregar_auditoria_completa,
)
from app.services.auditorias.nota_conclusao import aplicar_snapshot_nota_na_auditoria
from app.services.auditorias.plano_acao import validar_plano_acao_para_transicao


def submeter_auditoria(session: Session, *, ator: Usuario, auditoria_id: int) -> Auditoria:
    auditoria, equipe_ids = carregar_auditoria_no_alcance(
        session, ator=ator, auditoria_id=auditoria_id
    )
    validar_transicao_submissao(
        status_atual=auditoria.status,
        usuario_id=ator.id,
        usuario_role=ator.role,
        equipe_ids=equipe_ids,
        realizado_por_id=auditoria.realizado_por_id,
        situacoes_atividades=[a.situacao for a in auditoria.atividades],
        atividades_para_nc=[
            (a.situacao, a.nao_conformidade, a.recomendacao, a.nao_realizada_nesta_visita)
            for a in auditoria.atividades
        ],
    )
    validar_plano_acao_para_transicao(auditoria)
    auditoria.status = StatusAuditoria.PENDENTE_REVISAO
    auditoria.atualizado_em = utc_now()
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="Auditoria",
        entidade_id=auditoria.id,
        acao="SUBMETER_AUDITORIA",
        ator_id=ator.id,
    )
    session.commit()
    return recarregar_auditoria_completa(session, auditoria.id)


def aprovar_auditoria(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    dados: AprovarAuditoriaRequest,
) -> Auditoria:
    auditoria, equipe_ids = carregar_auditoria_no_alcance(
        session, ator=ator, auditoria_id=auditoria_id
    )
    override = validar_transicao_aprovacao(
        status_atual=auditoria.status,
        revisor_id=ator.id,
        revisor_role=ator.role,
        equipe_ids=equipe_ids,
        realizado_por_id=auditoria.realizado_por_id,
        justificativa_override=dados.justificativa_override,
    )
    auditoria.status = StatusAuditoria.APROVADO
    auditoria.aprovado_por_id = ator.id
    auditoria.atualizado_em = utc_now()
    session.flush()

    detalhes: dict[str, Any] = {"override_administrativo": override}
    if override:
        detalhes["justificativa"] = (dados.justificativa_override or "").strip()
    registrar_trilha_auditoria(
        session,
        entidade="Auditoria",
        entidade_id=auditoria.id,
        acao="APROVAR_AUDITORIA",
        ator_id=ator.id,
        detalhes=detalhes,
    )
    session.commit()
    return recarregar_auditoria_completa(session, auditoria.id)


def rejeitar_auditoria(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    dados: RejeitarAuditoriaRequest,
) -> Auditoria:
    auditoria, equipe_ids = carregar_auditoria_no_alcance(
        session, ator=ator, auditoria_id=auditoria_id
    )
    validar_transicao_rejeicao(
        status_atual=auditoria.status,
        revisor_id=ator.id,
        revisor_role=ator.role,
        equipe_ids=equipe_ids,
        realizado_por_id=auditoria.realizado_por_id,
        notas_revisao=dados.notas_revisao,
    )
    auditoria.status = StatusAuditoria.EM_ELABORACAO
    auditoria.notas_revisao = dados.notas_revisao.strip()
    auditoria.atualizado_em = utc_now()
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="Auditoria",
        entidade_id=auditoria.id,
        acao="REJEITAR_AUDITORIA",
        ator_id=ator.id,
    )
    session.commit()
    return recarregar_auditoria_completa(session, auditoria.id)


def concluir_auditoria(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    dados: ConcluirAuditoriaRequest,
) -> Auditoria:
    auditoria, equipe_ids = carregar_auditoria_no_alcance(
        session, ator=ator, auditoria_id=auditoria_id
    )
    forcada = validar_transicao_conclusao(
        status_atual=auditoria.status,
        usuario_id=ator.id,
        usuario_role=ator.role,
        equipe_ids=equipe_ids,
        realizado_por_id=auditoria.realizado_por_id,
        contexto_apresentacao=dados.contexto_apresentacao,
        forcar_conclusao=dados.forcar_conclusao,
        justificativa_forcada=dados.justificativa_forcada,
    )
    if not forcada:
        validar_plano_acao_para_transicao(auditoria)
        aplicar_snapshot_nota_na_auditoria(session, auditoria)
    instante = utc_now()
    auditoria.status = StatusAuditoria.CONCLUIDO
    auditoria.contexto_apresentacao = dados.contexto_apresentacao.strip()
    auditoria.concluido_em = instante
    if auditoria.data_final is None:
        auditoria.data_final = instante.date()
    auditoria.atualizado_em = instante
    session.flush()

    detalhes: dict[str, Any] = {"conclusao_forcada": forcada}
    if auditoria.nota_final is not None:
        detalhes["nota_final"] = str(auditoria.nota_final)
    if forcada:
        detalhes["justificativa"] = (dados.justificativa_forcada or "").strip()
    registrar_trilha_auditoria(
        session,
        entidade="Auditoria",
        entidade_id=auditoria.id,
        acao="CONCLUIR_AUDITORIA",
        ator_id=ator.id,
        detalhes=detalhes,
    )
    session.commit()
    return recarregar_auditoria_completa(session, auditoria.id)
