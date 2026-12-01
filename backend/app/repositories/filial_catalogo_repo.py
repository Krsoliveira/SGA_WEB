from collections.abc import Sequence

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.entities import CatalogoAtividadePadrao, FilialCatalogoPadrao


def listar_catalogo_ids_da_filial(session: Session, filial_id: int) -> list[int]:
    stmt = (
        select(FilialCatalogoPadrao.catalogo_atividade_id)
        .where(FilialCatalogoPadrao.filial_id == filial_id)
        .order_by(FilialCatalogoPadrao.catalogo_atividade_id)
    )
    return list(session.scalars(stmt).all())


def adicionar_vinculos_filial_catalogo(
    session: Session,
    *,
    filial_id: int,
    catalogo_ids: Sequence[int],
) -> int:
    inseridos = 0
    for catalogo_id in catalogo_ids:
        existente = session.get(FilialCatalogoPadrao, (filial_id, catalogo_id))
        if existente is not None:
            continue
        session.add(FilialCatalogoPadrao(filial_id=filial_id, catalogo_atividade_id=catalogo_id))
        inseridos += 1
    return inseridos


def substituir_vinculos_filial_catalogo(
    session: Session,
    *,
    filial_id: int,
    catalogo_ids: Sequence[int] | None = None,
    itens: Sequence[tuple[int, bool]] | None = None,
) -> None:
    session.execute(delete(FilialCatalogoPadrao).where(FilialCatalogoPadrao.filial_id == filial_id))
    pares: Sequence[tuple[int, bool]] = (
        itens
        if itens is not None
        else [(catalogo_id, True) for catalogo_id in (catalogo_ids or ())]
    )
    for catalogo_id, obrigatoria in pares:
        session.add(
            FilialCatalogoPadrao(
                filial_id=filial_id,
                catalogo_atividade_id=catalogo_id,
                obrigatoria=obrigatoria,
            )
        )


def listar_catalogo_ativo_por_ids(
    session: Session,
    *,
    catalogo_ids: Sequence[int],
    tipo_negocio_id: int,
) -> list[CatalogoAtividadePadrao]:
    if not catalogo_ids:
        return []
    stmt = (
        select(CatalogoAtividadePadrao)
        .where(
            CatalogoAtividadePadrao.id.in_(catalogo_ids),
            CatalogoAtividadePadrao.tipo_negocio_id == tipo_negocio_id,
            CatalogoAtividadePadrao.ativa.is_(True),
        )
        .order_by(CatalogoAtividadePadrao.id)
    )
    return list(session.scalars(stmt).all())
