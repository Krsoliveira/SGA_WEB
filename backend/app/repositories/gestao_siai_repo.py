from decimal import Decimal

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session, selectinload

from app.domain.enums import Role, SituacaoPendencia
from app.models.entities import Auditoria, PendenciaUnidade, RecuperacaoFinanceira
from app.repositories.query_utils import DEFAULT_PAGE_SIZE, PaginaResultado, paginar_consulta


def _clausula_alcance_auditoria(
    *,
    usuario_id: int,
    role: Role,
    equipe_ids: set[int],
) -> ColumnElement[bool] | None:
    """Escopo anti-IDOR consistente com auditorias_repo.py."""
    if role == Role.ADMIN:
        return None
    if role == Role.MANAGER:
        return Auditoria.realizado_por_id.in_({usuario_id, *equipe_ids})
    return Auditoria.realizado_por_id == usuario_id


def buscar_pendencia_por_id(
    session: Session,
    pendencia_id: int,
) -> PendenciaUnidade | None:
    stmt = (
        select(PendenciaUnidade)
        .options(
            selectinload(PendenciaUnidade.filial),
            selectinload(PendenciaUnidade.auditoria_origem),
            selectinload(PendenciaUnidade.auditoria_solucao),
            selectinload(PendenciaUnidade.criado_por),
        )
        .where(PendenciaUnidade.id == pendencia_id)
        .execution_options(populate_existing=True)
    )
    return session.scalar(stmt)


def listar_pendencias_paginado(
    session: Session,
    *,
    usuario_id: int,
    role: Role,
    equipe_ids: set[int],
    filial_id: int | None = None,
    situacao: SituacaoPendencia | None = None,
    auditoria_origem_id: int | None = None,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
) -> PaginaResultado[PendenciaUnidade]:
    stmt = (
        select(PendenciaUnidade)
        .join(Auditoria, PendenciaUnidade.auditoria_origem_id == Auditoria.id)
        .options(
            selectinload(PendenciaUnidade.filial),
            selectinload(PendenciaUnidade.auditoria_origem),
            selectinload(PendenciaUnidade.auditoria_solucao),
            selectinload(PendenciaUnidade.criado_por),
        )
    )
    alcance = _clausula_alcance_auditoria(usuario_id=usuario_id, role=role, equipe_ids=equipe_ids)
    if alcance is not None:
        stmt = stmt.where(alcance)
    if filial_id is not None:
        stmt = stmt.where(PendenciaUnidade.filial_id == filial_id)
    if situacao is not None:
        stmt = stmt.where(PendenciaUnidade.situacao == situacao)
    if auditoria_origem_id is not None:
        stmt = stmt.where(PendenciaUnidade.auditoria_origem_id == auditoria_origem_id)

    stmt = stmt.order_by(PendenciaUnidade.criado_em.desc(), PendenciaUnidade.id.desc())
    return paginar_consulta(session, stmt, page=page, size=size)


def contar_pendencias_abertas(
    session: Session,
    *,
    usuario_id: int,
    role: Role,
    equipe_ids: set[int],
) -> int:
    stmt = (
        select(func.count(PendenciaUnidade.id))
        .join(Auditoria, PendenciaUnidade.auditoria_origem_id == Auditoria.id)
        .where(PendenciaUnidade.situacao != SituacaoPendencia.SOLUCIONADA)
    )
    alcance = _clausula_alcance_auditoria(usuario_id=usuario_id, role=role, equipe_ids=equipe_ids)
    if alcance is not None:
        stmt = stmt.where(alcance)
    return int(session.scalar(stmt) or 0)


def buscar_recuperacao_por_id(
    session: Session,
    recuperacao_id: int,
) -> RecuperacaoFinanceira | None:
    stmt = (
        select(RecuperacaoFinanceira)
        .options(
            selectinload(RecuperacaoFinanceira.filial),
            selectinload(RecuperacaoFinanceira.auditoria),
            selectinload(RecuperacaoFinanceira.registrado_por),
        )
        .where(RecuperacaoFinanceira.id == recuperacao_id)
        .execution_options(populate_existing=True)
    )
    return session.scalar(stmt)


def listar_recuperacoes_paginado(
    session: Session,
    *,
    usuario_id: int,
    role: Role,
    equipe_ids: set[int],
    filial_id: int | None = None,
    auditoria_id: int | None = None,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
) -> PaginaResultado[RecuperacaoFinanceira]:
    stmt = (
        select(RecuperacaoFinanceira)
        .join(Auditoria, RecuperacaoFinanceira.auditoria_id == Auditoria.id)
        .options(
            selectinload(RecuperacaoFinanceira.filial),
            selectinload(RecuperacaoFinanceira.auditoria),
            selectinload(RecuperacaoFinanceira.registrado_por),
        )
    )
    alcance = _clausula_alcance_auditoria(usuario_id=usuario_id, role=role, equipe_ids=equipe_ids)
    if alcance is not None:
        stmt = stmt.where(alcance)
    if filial_id is not None:
        stmt = stmt.where(RecuperacaoFinanceira.filial_id == filial_id)
    if auditoria_id is not None:
        stmt = stmt.where(RecuperacaoFinanceira.auditoria_id == auditoria_id)

    stmt = stmt.order_by(
        RecuperacaoFinanceira.data_recuperacao.desc(),
        RecuperacaoFinanceira.id.desc(),
    )
    return paginar_consulta(session, stmt, page=page, size=size)


def somar_total_recuperado(
    session: Session,
    *,
    usuario_id: int,
    role: Role,
    equipe_ids: set[int],
) -> Decimal:
    stmt = select(func.coalesce(func.sum(RecuperacaoFinanceira.valor), 0)).join(
        Auditoria, RecuperacaoFinanceira.auditoria_id == Auditoria.id
    )
    alcance = _clausula_alcance_auditoria(usuario_id=usuario_id, role=role, equipe_ids=equipe_ids)
    if alcance is not None:
        stmt = stmt.where(alcance)
    bruto = session.scalar(stmt)
    if bruto is None:
        return Decimal("0.00")
    return Decimal(str(bruto)).quantize(Decimal("0.01"))
