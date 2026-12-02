from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.domain.enums import SituacaoCronograma, StatusAuditoria
from app.models.entities import Auditoria, CronogramaVisita, Filial, PlanejamentoAnualUnidade
from app.repositories.query_utils import DEFAULT_PAGE_SIZE, PaginaResultado, paginar_consulta

_STATUS_AUDITORIA_REALIZADA = (StatusAuditoria.APROVADO, StatusAuditoria.CONCLUIDO)


def listar_filiais_ativas_por_codigo(session: Session) -> list[Filial]:
    stmt = (
        select(Filial).where(Filial.ativa.is_(True)).order_by(Filial.codigo.asc(), Filial.id.asc())
    )
    return list(session.scalars(stmt).all())


def listar_metas_por_ano(session: Session, ano: int) -> list[PlanejamentoAnualUnidade]:
    stmt = select(PlanejamentoAnualUnidade).where(PlanejamentoAnualUnidade.ano == ano)
    return list(session.scalars(stmt).all())


def buscar_meta_por_ano_e_filial(
    session: Session,
    *,
    ano: int,
    filial_id: int,
) -> PlanejamentoAnualUnidade | None:
    stmt = select(PlanejamentoAnualUnidade).where(
        PlanejamentoAnualUnidade.ano == ano,
        PlanejamentoAnualUnidade.filial_id == filial_id,
    )
    return session.scalar(stmt)


def listar_auditorias_realizadas_no_ano(
    session: Session,
    *,
    ano: int,
    filial_id: int | None = None,
) -> list[tuple[int, date]]:
    inicio_ano = date(ano, 1, 1)
    fim_ano = date(ano, 12, 31)
    stmt = select(Auditoria.filial_id, Auditoria.data_inicio).where(
        Auditoria.status.in_(_STATUS_AUDITORIA_REALIZADA),
        Auditoria.data_inicio >= inicio_ano,
        Auditoria.data_inicio <= fim_ano,
    )
    if filial_id is not None:
        stmt = stmt.where(Auditoria.filial_id == filial_id)
    return [(int(fid), data_ini) for fid, data_ini in session.execute(stmt).all()]


def buscar_auditoria_por_id(session: Session, auditoria_id: int) -> Auditoria | None:
    return session.get(Auditoria, auditoria_id)


def buscar_visita_cronograma_por_id(
    session: Session,
    visita_id: int,
) -> CronogramaVisita | None:
    stmt = (
        select(CronogramaVisita)
        .options(
            selectinload(CronogramaVisita.filial),
            selectinload(CronogramaVisita.auditor_lider),
            selectinload(CronogramaVisita.auditoria),
        )
        .where(CronogramaVisita.id == visita_id)
        .execution_options(populate_existing=True)
    )
    return session.scalar(stmt)


def listar_cronograma_paginado(
    session: Session,
    *,
    ano: int | None = None,
    trimestre: int | None = None,
    filial_id: int | None = None,
    situacao: SituacaoCronograma | None = None,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
) -> PaginaResultado[CronogramaVisita]:
    stmt = select(CronogramaVisita).options(
        selectinload(CronogramaVisita.filial),
        selectinload(CronogramaVisita.auditor_lider),
        selectinload(CronogramaVisita.auditoria),
    )
    if ano is not None:
        stmt = stmt.where(CronogramaVisita.ano == ano)
    if trimestre is not None:
        stmt = stmt.where(CronogramaVisita.trimestre == trimestre)
    if filial_id is not None:
        stmt = stmt.where(CronogramaVisita.filial_id == filial_id)
    if situacao is not None:
        stmt = stmt.where(CronogramaVisita.situacao == situacao)

    stmt = stmt.order_by(
        CronogramaVisita.data_inicio_prevista.asc(),
        CronogramaVisita.id.asc(),
    )
    return paginar_consulta(session, stmt, page=page, size=size)
