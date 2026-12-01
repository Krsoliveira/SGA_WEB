from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.domain.enums import Role
from app.models.entities import Usuario
from app.repositories.query_utils import (
    DEFAULT_PAGE_SIZE,
    LIKE_ESCAPE_CHAR,
    PaginaResultado,
    padrao_contem_like,
    paginar_consulta,
)


def buscar_usuario_por_id(session: Session, usuario_id: int) -> Usuario | None:
    return session.get(Usuario, usuario_id)


def buscar_usuario_por_identificador(session: Session, identificador: str) -> Usuario | None:
    termo = identificador.strip().lower()
    stmt = select(Usuario).where(
        or_(
            func.lower(Usuario.codigo) == termo,
            func.lower(Usuario.username) == termo,
        )
    )
    return session.scalar(stmt)


def existe_usuario_com_codigo(
    session: Session,
    codigo: str,
    *,
    ignorar_id: int | None = None,
) -> bool:
    stmt = select(Usuario.id).where(func.lower(Usuario.codigo) == codigo.strip().lower())
    if ignorar_id is not None:
        stmt = stmt.where(Usuario.id != ignorar_id)
    return session.scalar(stmt) is not None


def existe_usuario_com_username(
    session: Session,
    username: str,
    *,
    ignorar_id: int | None = None,
) -> bool:
    stmt = select(Usuario.id).where(func.lower(Usuario.username) == username.strip().lower())
    if ignorar_id is not None:
        stmt = stmt.where(Usuario.id != ignorar_id)
    return session.scalar(stmt) is not None


def contar_admins_ativos(session: Session, *, ignorar_id: int | None = None) -> int:
    stmt = select(func.count(Usuario.id)).where(
        Usuario.role == Role.ADMIN,
        Usuario.ativo.is_(True),
    )
    if ignorar_id is not None:
        stmt = stmt.where(Usuario.id != ignorar_id)
    return int(session.scalar(stmt) or 0)


def listar_ids_equipe_do_gerente(session: Session, gerente_id: int) -> set[int]:
    stmt = select(Usuario.id).where(Usuario.gerente_id == gerente_id)
    return set(session.scalars(stmt).all())


def listar_usuarios_ativos_por_ids(session: Session, usuario_ids: list[int]) -> list[Usuario]:
    if not usuario_ids:
        return []
    stmt = (
        select(Usuario)
        .where(Usuario.id.in_(usuario_ids), Usuario.ativo.is_(True))
        .order_by(Usuario.id.asc())
    )
    return list(session.scalars(stmt).all())


def listar_usuarios_paginados(
    session: Session,
    *,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
    busca: str | None = None,
    role: Role | None = None,
    ativo: bool | None = None,
    restrito_ao_gerente_id: int | None = None,
) -> PaginaResultado[Usuario]:
    stmt = select(Usuario)

    if restrito_ao_gerente_id is not None:
        stmt = stmt.where(
            or_(
                Usuario.id == restrito_ao_gerente_id,
                Usuario.gerente_id == restrito_ao_gerente_id,
            )
        )

    if role is not None:
        stmt = stmt.where(Usuario.role == role)

    if ativo is not None:
        stmt = stmt.where(Usuario.ativo.is_(ativo))

    if busca and busca.strip():
        padrao = padrao_contem_like(busca)
        stmt = stmt.where(
            or_(
                Usuario.codigo.ilike(padrao, escape=LIKE_ESCAPE_CHAR),
                Usuario.nome_completo.ilike(padrao, escape=LIKE_ESCAPE_CHAR),
                Usuario.username.ilike(padrao, escape=LIKE_ESCAPE_CHAR),
            )
        )

    stmt = stmt.order_by(Usuario.nome_completo.asc(), Usuario.id.asc())
    return paginar_consulta(session, stmt, page=page, size=size)
