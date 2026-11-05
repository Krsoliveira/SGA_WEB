from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.domain.enums import StatusPOP
from app.models.entities import POP, AtividadeAuditoria
from app.repositories.query_utils import (
    DEFAULT_PAGE_SIZE,
    LIKE_ESCAPE_CHAR,
    PaginaResultado,
    padrao_contem_like,
    paginar_consulta,
)


def buscar_pop_com_passos(session: Session, pop_id: int) -> POP | None:
    stmt = (
        select(POP)
        .options(selectinload(POP.passos), selectinload(POP.categoria))
        .where(POP.id == pop_id)
    )
    return session.scalar(stmt)


def pop_possui_auditorias_vinculadas(session: Session, pop_id: int) -> bool:
    stmt = select(AtividadeAuditoria.id).where(AtividadeAuditoria.pop_origem_id == pop_id).limit(1)
    return session.scalar(stmt) is not None


def listar_pops_publicados_por_categoria(session: Session, categoria_id: int) -> list[POP]:
    stmt = (
        select(POP)
        .where(
            POP.categoria_id == categoria_id,
            POP.status == StatusPOP.PUBLICADO,
        )
        .order_by(POP.id.asc())
    )
    return list(session.scalars(stmt).all())


def listar_pops_paginados(
    session: Session,
    *,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
    busca: str | None = None,
    categoria_id: int | None = None,
    status: StatusPOP | None = None,
    auditor_id_restrito: int | None = None,
) -> PaginaResultado[POP]:
    stmt = select(POP)

    if auditor_id_restrito is not None:
        stmt = stmt.where(
            or_(
                POP.status == StatusPOP.PUBLICADO,
                POP.autor_id == auditor_id_restrito,
            )
        )

    if categoria_id is not None:
        stmt = stmt.where(POP.categoria_id == categoria_id)

    if status is not None:
        stmt = stmt.where(POP.status == status)

    if busca and busca.strip():
        padrao = padrao_contem_like(busca)
        stmt = stmt.where(POP.titulo.ilike(padrao, escape=LIKE_ESCAPE_CHAR))

    stmt = stmt.order_by(POP.atualizado_em.desc(), POP.id.desc())
    return paginar_consulta(session, stmt, page=page, size=size)

