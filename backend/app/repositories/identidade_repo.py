from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.entities import (
    CatalogoAtividadePadrao,
    CatalogoAtividadePesoHistorico,
    CatalogoAtividadeVersao,
    TipoNegocio,
)
from app.repositories.query_utils import (
    DEFAULT_PAGE_SIZE,
    LIKE_ESCAPE_CHAR,
    PaginaResultado,
    padrao_contem_like,
    paginar_consulta,
)


def buscar_tipo_negocio_por_id(session: Session, tipo_id: int) -> TipoNegocio | None:
    return session.get(TipoNegocio, tipo_id)


def buscar_tipo_negocio_por_codigo(session: Session, codigo: str) -> TipoNegocio | None:
    stmt = select(TipoNegocio).where(func.upper(TipoNegocio.codigo) == codigo.upper())
    return session.scalar(stmt)


def existe_tipo_negocio_com_codigo(
    session: Session, codigo: str, *, ignorar_id: int | None = None
) -> bool:
    stmt = select(TipoNegocio.id).where(func.upper(TipoNegocio.codigo) == codigo.upper())
    if ignorar_id is not None:
        stmt = stmt.where(TipoNegocio.id != ignorar_id)
    return session.scalar(stmt) is not None


def existe_tipo_negocio_com_nome(
    session: Session, nome: str, *, ignorar_id: int | None = None
) -> bool:
    stmt = select(TipoNegocio.id).where(func.lower(TipoNegocio.nome) == nome.lower())
    if ignorar_id is not None:
        stmt = stmt.where(TipoNegocio.id != ignorar_id)
    return session.scalar(stmt) is not None


def listar_tipos_negocio_paginados(
    session: Session,
    *,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
    busca: str | None = None,
    ativa: bool | None = None,
) -> PaginaResultado[TipoNegocio]:
    stmt = select(TipoNegocio)
    if ativa is not None:
        stmt = stmt.where(TipoNegocio.ativa.is_(ativa))
    if busca and busca.strip():
        padrao = padrao_contem_like(busca)
        stmt = stmt.where(
            or_(
                TipoNegocio.nome.ilike(padrao, escape=LIKE_ESCAPE_CHAR),
                TipoNegocio.codigo.ilike(padrao, escape=LIKE_ESCAPE_CHAR),
            )
        )
    stmt = stmt.order_by(TipoNegocio.nome.asc(), TipoNegocio.id.asc())
    return paginar_consulta(session, stmt, page=page, size=size)


def buscar_catalogo_por_id(session: Session, catalogo_id: int) -> CatalogoAtividadePadrao | None:
    return session.get(CatalogoAtividadePadrao, catalogo_id)


def buscar_catalogo_por_uuid(session: Session, item_uuid: UUID) -> CatalogoAtividadePadrao | None:
    stmt = select(CatalogoAtividadePadrao).where(CatalogoAtividadePadrao.uuid == item_uuid)
    return session.scalar(stmt)


def listar_catalogo_ativo_por_tipo_negocio(
    session: Session,
    tipo_negocio_id: int,
) -> list[CatalogoAtividadePadrao]:
    """Itens ativos do catálogo para herança na abertura do relatório (Fase 3)."""
    stmt = (
        select(CatalogoAtividadePadrao)
        .where(
            CatalogoAtividadePadrao.tipo_negocio_id == tipo_negocio_id,
            CatalogoAtividadePadrao.ativa.is_(True),
        )
        .order_by(CatalogoAtividadePadrao.titulo.asc(), CatalogoAtividadePadrao.id.asc())
    )
    return list(session.scalars(stmt).all())


def listar_catalogo_paginado(
    session: Session,
    *,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
    busca: str | None = None,
    tipo_negocio_id: int | None = None,
    ativa: bool | None = None,
) -> PaginaResultado[CatalogoAtividadePadrao]:
    stmt = select(CatalogoAtividadePadrao)
    if tipo_negocio_id is not None:
        stmt = stmt.where(CatalogoAtividadePadrao.tipo_negocio_id == tipo_negocio_id)
    if ativa is not None:
        stmt = stmt.where(CatalogoAtividadePadrao.ativa.is_(ativa))
    if busca and busca.strip():
        padrao = padrao_contem_like(busca)
        stmt = stmt.where(CatalogoAtividadePadrao.titulo.ilike(padrao, escape=LIKE_ESCAPE_CHAR))
    stmt = stmt.order_by(CatalogoAtividadePadrao.titulo.asc(), CatalogoAtividadePadrao.id.asc())
    return paginar_consulta(session, stmt, page=page, size=size)


def listar_historico_peso_paginado(
    session: Session,
    *,
    catalogo_id: int,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
) -> PaginaResultado[CatalogoAtividadePesoHistorico]:
    stmt = (
        select(CatalogoAtividadePesoHistorico)
        .where(CatalogoAtividadePesoHistorico.catalogo_atividade_id == catalogo_id)
        .order_by(
            CatalogoAtividadePesoHistorico.alterado_em.desc(),
            CatalogoAtividadePesoHistorico.id.desc(),
        )
    )
    return paginar_consulta(session, stmt, page=page, size=size)


def listar_versoes_catalogo_paginado(
    session: Session,
    *,
    catalogo_id: int,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
) -> PaginaResultado[CatalogoAtividadeVersao]:
    stmt = (
        select(CatalogoAtividadeVersao)
        .where(CatalogoAtividadeVersao.catalogo_atividade_id == catalogo_id)
        .order_by(
            CatalogoAtividadeVersao.versao.desc(),
            CatalogoAtividadeVersao.id.desc(),
        )
    )
    return paginar_consulta(session, stmt, page=page, size=size)
