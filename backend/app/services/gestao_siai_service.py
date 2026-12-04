from sqlalchemy.orm import Session

from app.core.errors import (
    AcessoNegadoError,
    ConflitoDeEstadoError,
    RecursoNaoEncontradoError,
    RegraDeNegocioError,
)
from app.domain.enums import Role, SituacaoPendencia, StatusAuditoria
from app.models.base import utc_now
from app.models.entities import PendenciaUnidade, RecuperacaoFinanceira, Usuario
from app.repositories.auditorias_repo import buscar_atividade
from app.repositories.gestao_siai_repo import (
    buscar_pendencia_por_id,
    buscar_recuperacao_por_id,
    listar_pendencias_paginado,
    listar_recuperacoes_paginado,
)
from app.repositories.query_utils import DEFAULT_PAGE_SIZE, PaginaResultado
from app.repositories.trilha_repo import registrar_trilha_auditoria
from app.schemas.gestao_siai import (
    PendenciaCreateRequest,
    PendenciaUpdateRequest,
    RecuperacaoCreateRequest,
)
from app.services.auditorias.alcance import carregar_auditoria_resumo_no_alcance, equipe_do_ator


def _validar_atividade_da_auditoria(
    session: Session,
    *,
    auditoria_id: int,
    atividade_id: int | None,
) -> None:
    if atividade_id is None:
        return
    atividade = buscar_atividade(session, atividade_id)
    if atividade is None or atividade.auditoria_id != auditoria_id:
        raise RegraDeNegocioError("A atividade informada não pertence à auditoria informada.")


def _recarregar_pendencia(session: Session, pendencia_id: int) -> PendenciaUnidade:
    pendencia = buscar_pendencia_por_id(session, pendencia_id)
    if pendencia is None:  # pragma: no cover - linha acabou de ser persistida
        raise RecursoNaoEncontradoError("Pendência da unidade não encontrada.")
    return pendencia


def _recarregar_recuperacao(session: Session, recuperacao_id: int) -> RecuperacaoFinanceira:
    recuperacao = buscar_recuperacao_por_id(session, recuperacao_id)
    if recuperacao is None:  # pragma: no cover - linha acabou de ser persistida
        raise RecursoNaoEncontradoError("Recuperação financeira não encontrada.")
    return recuperacao


def listar_pendencias(
    session: Session,
    *,
    ator: Usuario,
    filial_id: int | None = None,
    situacao: SituacaoPendencia | None = None,
    auditoria_origem_id: int | None = None,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
) -> PaginaResultado[PendenciaUnidade]:
    return listar_pendencias_paginado(
        session,
        usuario_id=ator.id,
        role=ator.role,
        equipe_ids=equipe_do_ator(session, ator),
        filial_id=filial_id,
        situacao=situacao,
        auditoria_origem_id=auditoria_origem_id,
        page=page,
        size=size,
    )


def criar_pendencia(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    dados: PendenciaCreateRequest,
) -> PendenciaUnidade:
    auditoria = carregar_auditoria_resumo_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    _validar_atividade_da_auditoria(
        session,
        auditoria_id=auditoria.id,
        atividade_id=dados.atividade_origem_id,
    )

    agora = utc_now()
    pendencia = PendenciaUnidade(
        filial_id=auditoria.filial_id,
        auditoria_origem_id=auditoria.id,
        atividade_origem_id=dados.atividade_origem_id,
        descricao=dados.descricao,
        situacao=SituacaoPendencia.ABERTA,
        reincidente=dados.reincidente,
        criado_por_id=ator.id,
        criado_em=agora,
        atualizado_em=agora,
    )
    session.add(pendencia)
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="PendenciaUnidade",
        entidade_id=pendencia.id,
        acao="CRIAR_PENDENCIA",
        ator_id=ator.id,
        detalhes={
            "auditoria_origem_id": auditoria.id,
            "filial_id": auditoria.filial_id,
            "reincidente": pendencia.reincidente,
        },
    )
    session.commit()
    return _recarregar_pendencia(session, pendencia.id)


def atualizar_pendencia(
    session: Session,
    *,
    ator: Usuario,
    pendencia_id: int,
    dados: PendenciaUpdateRequest,
) -> PendenciaUnidade:
    pendencia = buscar_pendencia_por_id(session, pendencia_id)
    if pendencia is None:
        raise RecursoNaoEncontradoError("Pendência da unidade não encontrada.")
    carregar_auditoria_resumo_no_alcance(
        session, ator=ator, auditoria_id=pendencia.auditoria_origem_id
    )

    campos = dados.model_fields_set
    if "auditoria_solucao_id" in campos and dados.auditoria_solucao_id is not None:
        auditoria_solucao = carregar_auditoria_resumo_no_alcance(
            session,
            ator=ator,
            auditoria_id=dados.auditoria_solucao_id,
        )
        if auditoria_solucao.filial_id != pendencia.filial_id:
            raise RegraDeNegocioError(
                "A auditoria de solução deve pertencer à mesma unidade da pendência."
            )

    if "evolucao" in campos:
        pendencia.evolucao = dados.evolucao
    if "situacao" in campos and dados.situacao is not None:
        pendencia.situacao = dados.situacao
    if "reincidente" in campos and dados.reincidente is not None:
        pendencia.reincidente = dados.reincidente
    if "auditoria_solucao_id" in campos:
        pendencia.auditoria_solucao_id = dados.auditoria_solucao_id
    if "data_solucao" in campos:
        pendencia.data_solucao = dados.data_solucao

    agora = utc_now()
    if pendencia.situacao == SituacaoPendencia.SOLUCIONADA and pendencia.data_solucao is None:
        pendencia.data_solucao = agora.date()
    pendencia.atualizado_em = agora

    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="PendenciaUnidade",
        entidade_id=pendencia.id,
        acao="ATUALIZAR_PENDENCIA",
        ator_id=ator.id,
        detalhes={
            "campos_alterados": sorted(campos),
            "situacao": str(pendencia.situacao),
        },
    )
    session.commit()
    return _recarregar_pendencia(session, pendencia.id)


def listar_recuperacoes(
    session: Session,
    *,
    ator: Usuario,
    filial_id: int | None = None,
    auditoria_id: int | None = None,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
) -> PaginaResultado[RecuperacaoFinanceira]:
    return listar_recuperacoes_paginado(
        session,
        usuario_id=ator.id,
        role=ator.role,
        equipe_ids=equipe_do_ator(session, ator),
        filial_id=filial_id,
        auditoria_id=auditoria_id,
        page=page,
        size=size,
    )


def criar_recuperacao(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    dados: RecuperacaoCreateRequest,
) -> RecuperacaoFinanceira:
    auditoria = carregar_auditoria_resumo_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    _validar_atividade_da_auditoria(
        session,
        auditoria_id=auditoria.id,
        atividade_id=dados.atividade_id,
    )

    agora = utc_now()
    recuperacao = RecuperacaoFinanceira(
        filial_id=auditoria.filial_id,
        auditoria_id=auditoria.id,
        atividade_id=dados.atividade_id,
        valor=dados.valor,
        data_recuperacao=dados.data_recuperacao,
        descricao=dados.descricao,
        registrado_por_id=ator.id,
        criado_em=agora,
        atualizado_em=agora,
    )
    session.add(recuperacao)
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="RecuperacaoFinanceira",
        entidade_id=recuperacao.id,
        acao="CRIAR_RECUPERACAO",
        ator_id=ator.id,
        detalhes={
            "auditoria_id": auditoria.id,
            "filial_id": auditoria.filial_id,
            "valor": str(recuperacao.valor),
        },
    )
    session.commit()
    return _recarregar_recuperacao(session, recuperacao.id)


def remover_recuperacao(
    session: Session,
    *,
    ator: Usuario,
    recuperacao_id: int,
) -> None:
    recuperacao = buscar_recuperacao_por_id(session, recuperacao_id)
    if recuperacao is None:
        raise RecursoNaoEncontradoError("Recuperação financeira não encontrada.")
    auditoria = carregar_auditoria_resumo_no_alcance(
        session, ator=ator, auditoria_id=recuperacao.auditoria_id
    )
    if auditoria.status == StatusAuditoria.CONCLUIDO:
        raise ConflitoDeEstadoError(
            "Relatório concluído está bloqueado para remoção de recuperações financeiras."
        )
    if ator.role not in (Role.MANAGER, Role.ADMIN) and recuperacao.registrado_por_id != ator.id:
        raise AcessoNegadoError(
            "Apenas o autor, gerentes ou administradores podem remover esta recuperação."
        )

    valor_removido = str(recuperacao.valor)
    session.delete(recuperacao)
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="RecuperacaoFinanceira",
        entidade_id=recuperacao_id,
        acao="REMOVER_RECUPERACAO",
        ator_id=ator.id,
        detalhes={
            "auditoria_id": auditoria.id,
            "valor": valor_removido,
        },
    )
    session.commit()
