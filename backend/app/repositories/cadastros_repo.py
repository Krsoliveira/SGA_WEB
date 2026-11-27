from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.entities import Categoria, Filial
from app.repositories.query_utils import (
    DEFAULT_PAGE_SIZE,
    LIKE_ESCAPE_CHAR,
    PaginaResultado,
    padrao_contem_like,
    paginar_consulta,
)


def buscar_filial_por_id(session: Session, filial_id: int) -> Filial | None:
    stmt = (
        select(Filial).options(selectinload(Filial.vinculos_catalogo)).where(Filial.id == filial_id)
    )
    return session.scalar(stmt)


def existe_filial_com_nome(
    session: Session,
    nome: str,
    *,
    ignorar_id: int | None = None,
) -> bool:
    stmt = select(Filial.id).where(func.lower(Filial.nome) == nome.strip().lower())
    if ignorar_id is not None:
        stmt = stmt.where(Filial.id != ignorar_id)
    return session.scalar(stmt) is not None


def listar_filiais_paginadas(
    session: Session,
    *,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
    busca: str | None = None,
    ativa: bool | None = None,
) -> PaginaResultado[Filial]:
    stmt = select(Filial).options(selectinload(Filial.vinculos_catalogo))

    if ativa is not None:
        stmt = stmt.where(Filial.ativa.is_(ativa))

    if busca and busca.strip():
        padrao = padrao_contem_like(busca)
        stmt = stmt.where(
            or_(
                Filial.nome.ilike(padrao, escape=LIKE_ESCAPE_CHAR),
                Filial.cidade.ilike(padrao, escape=LIKE_ESCAPE_CHAR),
            )
        )

    stmt = stmt.order_by(Filial.nome.asc(), Filial.id.asc())
    return paginar_consulta(session, stmt, page=page, size=size)


def buscar_categoria_por_id(session: Session, categoria_id: int) -> Categoria | None:
    return session.get(Categoria, categoria_id)


def existe_categoria_com_nome(
    session: Session,
    nome: str,
    *,
    ignorar_id: int | None = None,
) -> bool:
    stmt = select(Categoria.id).where(func.lower(Categoria.nome) == nome.strip().lower())
    if ignorar_id is not None:
        stmt = stmt.where(Categoria.id != ignorar_id)
    return session.scalar(stmt) is not None


def listar_categorias_paginadas(
    session: Session,
    *,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
    busca: str | None = None,
    ativa: bool | None = None,
) -> PaginaResultado[Categoria]:
    stmt = select(Categoria)

    if ativa is not None:
        stmt = stmt.where(Categoria.ativa.is_(ativa))

    if busca and busca.strip():
        padrao = padrao_contem_like(busca)
        stmt = stmt.where(Categoria.nome.ilike(padrao, escape=LIKE_ESCAPE_CHAR))

    stmt = stmt.order_by(Categoria.nome.asc(), Categoria.id.asc())
    return paginar_consulta(session, stmt, page=page, size=size)


def proximo_codigo_filial(session: Session) -> int:
    atual = session.scalar(select(func.coalesce(func.max(Filial.codigo), 0)))
    return int(atual if atual is not None else 0) + 1


def proximo_codigo_categoria(session: Session) -> int:
    atual = session.scalar(select(func.coalesce(func.max(Categoria.codigo), 0)))
    return int(atual if atual is not None else 0) + 1
