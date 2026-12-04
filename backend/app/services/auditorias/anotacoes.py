from sqlalchemy.orm import Session

from app.core.errors import (
    AcessoNegadoError,
    ConflitoDeEstadoError,
    RecursoNaoEncontradoError,
)
from app.domain.enums import Role, SituacaoAnotacaoRevisao, StatusAuditoria
from app.models.base import utc_now
from app.models.entities import AtividadeAnotacaoRevisao, AtividadeAuditoria, Auditoria, Usuario
from app.repositories.auditorias_repo import (
    buscar_anotacao_por_id,
    buscar_atividade,
    listar_anotacoes_atividade_paginado,
)
from app.repositories.query_utils import DEFAULT_PAGE_SIZE, PaginaResultado
from app.repositories.trilha_repo import registrar_trilha_auditoria
from app.schemas.auditorias import (
    AnotacaoRevisaoCreateRequest,
    AnotacaoRevisaoResponderRequest,
)
from app.services.auditorias.alcance import carregar_auditoria_resumo_no_alcance


def _carregar_atividade_da_auditoria(
    session: Session,
    auditoria: Auditoria,
    atividade_id: int,
) -> AtividadeAuditoria:
    atividade = buscar_atividade(session, atividade_id)
    if atividade is None or atividade.auditoria_id != auditoria.id:
        raise RecursoNaoEncontradoError("Atividade não encontrada neste relatório.")
    return atividade


def _carregar_anotacao_da_atividade(
    session: Session,
    atividade: AtividadeAuditoria,
    anotacao_id: int,
) -> AtividadeAnotacaoRevisao:
    anotacao = buscar_anotacao_por_id(session, anotacao_id)
    if anotacao is None or anotacao.atividade_id != atividade.id:
        raise RecursoNaoEncontradoError("Anotação de revisão não encontrada nesta atividade.")
    return anotacao


def _recarregar_anotacao(session: Session, anotacao_id: int) -> AtividadeAnotacaoRevisao:
    anotacao = buscar_anotacao_por_id(session, anotacao_id)
    if anotacao is None:  # pragma: no cover - linha acabou de ser persistida
        raise RecursoNaoEncontradoError("Anotação de revisão não encontrada.")
    return anotacao


def listar_anotacoes_atividade(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    atividade_id: int,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
) -> PaginaResultado[AtividadeAnotacaoRevisao]:
    auditoria = carregar_auditoria_resumo_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    atividade = _carregar_atividade_da_auditoria(session, auditoria, atividade_id)
    return listar_anotacoes_atividade_paginado(
        session,
        atividade_id=atividade.id,
        page=page,
        size=size,
    )


def criar_anotacao_revisao(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    atividade_id: int,
    dados: AnotacaoRevisaoCreateRequest,
) -> AtividadeAnotacaoRevisao:
    if ator.role not in (Role.MANAGER, Role.ADMIN):
        raise AcessoNegadoError(
            "Apenas gerentes ou administradores podem registrar anotações de revisão."
        )
    auditoria = carregar_auditoria_resumo_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    if auditoria.status == StatusAuditoria.CONCLUIDO:
        raise ConflitoDeEstadoError(
            "Relatório concluído está bloqueado para novas anotações de revisão."
        )
    atividade = _carregar_atividade_da_auditoria(session, auditoria, atividade_id)

    anotacao = AtividadeAnotacaoRevisao(
        atividade_id=atividade.id,
        revisor_id=ator.id,
        obs_revisor=dados.obs_revisor,
        situacao=SituacaoAnotacaoRevisao.ABERTA,
    )
    session.add(anotacao)
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="Auditoria",
        entidade_id=auditoria.id,
        acao="CRIAR_ANOTACAO_REVISAO",
        ator_id=ator.id,
        detalhes={"atividade_id": atividade.id, "anotacao_id": anotacao.id},
    )
    session.commit()
    return _recarregar_anotacao(session, anotacao.id)


def responder_anotacao_revisao(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    atividade_id: int,
    anotacao_id: int,
    dados: AnotacaoRevisaoResponderRequest,
) -> AtividadeAnotacaoRevisao:
    auditoria = carregar_auditoria_resumo_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    if auditoria.status in (StatusAuditoria.CONCLUIDO, StatusAuditoria.APROVADO):
        raise ConflitoDeEstadoError(
            f"Relatório em estado '{auditoria.status}' não permite responder anotações de revisão."
        )
    atividade = _carregar_atividade_da_auditoria(session, auditoria, atividade_id)
    anotacao = _carregar_anotacao_da_atividade(session, atividade, anotacao_id)
    if anotacao.situacao == SituacaoAnotacaoRevisao.SANADA:
        raise ConflitoDeEstadoError("Anotação já sanada não pode receber novas respostas.")

    agora = utc_now()
    anotacao.obs_auditor = dados.obs_auditor
    anotacao.respondido_por_id = ator.id
    anotacao.respondido_em = agora
    anotacao.situacao = SituacaoAnotacaoRevisao.RESPONDIDA
    anotacao.atualizado_em = agora
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="Auditoria",
        entidade_id=auditoria.id,
        acao="RESPONDER_ANOTACAO_REVISAO",
        ator_id=ator.id,
        detalhes={"atividade_id": atividade.id, "anotacao_id": anotacao.id},
    )
    session.commit()
    return _recarregar_anotacao(session, anotacao.id)


def sanar_anotacao_revisao(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    atividade_id: int,
    anotacao_id: int,
) -> AtividadeAnotacaoRevisao:
    if ator.role not in (Role.MANAGER, Role.ADMIN):
        raise AcessoNegadoError(
            "Apenas gerentes ou administradores podem marcar anotações como sanadas."
        )
    auditoria = carregar_auditoria_resumo_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    if auditoria.status == StatusAuditoria.CONCLUIDO:
        raise ConflitoDeEstadoError(
            "Relatório concluído está bloqueado para alterações em anotações de revisão."
        )
    atividade = _carregar_atividade_da_auditoria(session, auditoria, atividade_id)
    anotacao = _carregar_anotacao_da_atividade(session, atividade, anotacao_id)

    anotacao.situacao = SituacaoAnotacaoRevisao.SANADA
    anotacao.atualizado_em = utc_now()
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="Auditoria",
        entidade_id=auditoria.id,
        acao="SANAR_ANOTACAO_REVISAO",
        ator_id=ator.id,
        detalhes={"atividade_id": atividade.id, "anotacao_id": anotacao.id},
    )
    session.commit()
    return _recarregar_anotacao(session, anotacao.id)


def marcar_anotacao_lida(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    atividade_id: int,
    anotacao_id: int,
) -> AtividadeAnotacaoRevisao:
    auditoria = carregar_auditoria_resumo_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    atividade = _carregar_atividade_da_auditoria(session, auditoria, atividade_id)
    anotacao = _carregar_anotacao_da_atividade(session, atividade, anotacao_id)

    if anotacao.lido_em is None:
        agora = utc_now()
        anotacao.lido_por_id = ator.id
        anotacao.lido_em = agora
        anotacao.atualizado_em = agora
        session.commit()
    return _recarregar_anotacao(session, anotacao.id)
