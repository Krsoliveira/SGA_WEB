from dataclasses import dataclass
from typing import Any, Literal
from uuid import UUID

from sqlalchemy import ColumnElement, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.domain.enums import Role, StatusAuditoria, StatusPOP
from app.models.entities import (
    POP,
    AnexoAuditoria,
    AtividadeAnotacaoRevisao,
    AtividadeAuditoria,
    Auditoria,
    AuditoriaColaborador,
    SequenciaRelatorioAnual,
)
from app.repositories.query_utils import (
    DEFAULT_PAGE_SIZE,
    LIKE_ESCAPE_CHAR,
    PaginaResultado,
    padrao_contem_like,
    paginar_consulta,
)

CampoOrdenacao = Literal["criado_em", "codigo_relatorio", "data_inicio", "status"]
DirecaoOrdenacao = Literal["asc", "desc"]

_COLUNAS_ORDENAVEIS: dict[str, Any] = {
    "criado_em": Auditoria.criado_em,
    "codigo_relatorio": Auditoria.codigo_relatorio,
    "data_inicio": Auditoria.data_inicio,
    "status": Auditoria.status,
}


@dataclass(frozen=True, slots=True)
class FiltrosAuditoria:
    busca: str | None = None
    status: StatusAuditoria | None = None
    filial_id: int | None = None
    categoria_id: int | None = None
    realizado_por_id: int | None = None
    ordenar_por: CampoOrdenacao = "criado_em"
    direcao: DirecaoOrdenacao = "desc"


def _clausula_alcance(
    *,
    usuario_id: int,
    role: Role,
    equipe_ids: set[int],
) -> ColumnElement[bool] | None:
    """Regra única de alcance, compartilhada por listagem e indicadores do dashboard."""
    if role == Role.ADMIN:
        return None
    if role == Role.MANAGER:
        return Auditoria.realizado_por_id.in_({usuario_id, *equipe_ids})
    return Auditoria.realizado_por_id == usuario_id


def buscar_ultima_auditoria_concluida_da_filial(
    session: Session,
    *,
    filial_id: int,
    excluir_auditoria_id: int | None = None,
) -> Auditoria | None:
    """Último relatório concluído da unidade, para comparativo §5.1."""
    stmt = (
        select(Auditoria)
        .options(selectinload(Auditoria.atividades))
        .where(
            Auditoria.filial_id == filial_id,
            Auditoria.status == StatusAuditoria.CONCLUIDO,
        )
    )
    if excluir_auditoria_id is not None:
        stmt = stmt.where(Auditoria.id != excluir_auditoria_id)
    stmt = stmt.order_by(
        Auditoria.concluido_em.desc().nulls_last(),
        Auditoria.id.desc(),
    ).limit(1)
    return session.scalar(stmt)


def buscar_auditoria_resumo(session: Session, auditoria_id: int) -> Auditoria | None:
    """Carrega apenas a linha base da auditoria, sem selectinload de relações."""
    return session.get(Auditoria, auditoria_id)


def buscar_auditoria_completa(
    session: Session,
    auditoria_id: int,
    *,
    populate_existing: bool = False,
) -> Auditoria | None:
    stmt = (
        select(Auditoria)
        .options(
            selectinload(Auditoria.atividades).selectinload(AtividadeAuditoria.anotacoes_revisao),
            selectinload(Auditoria.anexos),
            selectinload(Auditoria.categoria),
            selectinload(Auditoria.filial),
            selectinload(Auditoria.realizado_por),
            selectinload(Auditoria.vinculos_equipe).selectinload(AuditoriaColaborador.usuario),
        )
        .where(Auditoria.id == auditoria_id)
    )
    if populate_existing:
        stmt = stmt.execution_options(populate_existing=True)
    return session.scalar(stmt)


def listar_historico_visitas_atividade(
    session: Session,
    *,
    filial_id: int,
    catalogo_atividade_uuid: UUID,
    excluir_auditoria_id: int,
    usuario_id: int,
    role: Role,
    equipe_ids: set[int],
    limite: int = 2,
) -> list[tuple[AtividadeAuditoria, Auditoria]]:
    """Execuções anteriores do mesmo item de catálogo na mesma unidade.

    Relatório concluído é histórico comum da unidade; rascunho só aparece
    para quem tem alcance sobre ele (autor, gerente da equipe ou admin).
    """
    visivel = Auditoria.status == StatusAuditoria.CONCLUIDO
    alcance = _clausula_alcance(usuario_id=usuario_id, role=role, equipe_ids=equipe_ids)
    if alcance is not None:
        visivel = or_(visivel, alcance)
    stmt = (
        select(AtividadeAuditoria, Auditoria)
        .join(Auditoria, AtividadeAuditoria.auditoria_id == Auditoria.id)
        .where(
            Auditoria.filial_id == filial_id,
            AtividadeAuditoria.catalogo_atividade_uuid == catalogo_atividade_uuid,
            Auditoria.id != excluir_auditoria_id,
            visivel,
        )
        .order_by(
            Auditoria.data_inicio.desc(),
            Auditoria.id.desc(),
            AtividadeAuditoria.id.desc(),
        )
        .limit(limite)
    )
    return [(atividade, auditoria) for atividade, auditoria in session.execute(stmt).all()]


def buscar_atividade(session: Session, atividade_id: int) -> AtividadeAuditoria | None:
    return session.get(AtividadeAuditoria, atividade_id)


def buscar_anexo(session: Session, anexo_id: int) -> AnexoAuditoria | None:
    return session.get(AnexoAuditoria, anexo_id)


def listar_anotacoes_atividade_paginado(
    session: Session,
    *,
    atividade_id: int,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
) -> PaginaResultado[AtividadeAnotacaoRevisao]:
    stmt = (
        select(AtividadeAnotacaoRevisao)
        .options(
            selectinload(AtividadeAnotacaoRevisao.revisor),
            selectinload(AtividadeAnotacaoRevisao.respondido_por),
            selectinload(AtividadeAnotacaoRevisao.lido_por),
        )
        .where(AtividadeAnotacaoRevisao.atividade_id == atividade_id)
        .order_by(
            AtividadeAnotacaoRevisao.criado_em.desc(),
            AtividadeAnotacaoRevisao.id.desc(),
        )
    )
    return paginar_consulta(session, stmt, page=page, size=size)


def buscar_anotacao_por_id(
    session: Session,
    anotacao_id: int,
) -> AtividadeAnotacaoRevisao | None:
    stmt = (
        select(AtividadeAnotacaoRevisao)
        .options(
            selectinload(AtividadeAnotacaoRevisao.revisor),
            selectinload(AtividadeAnotacaoRevisao.respondido_por),
            selectinload(AtividadeAnotacaoRevisao.lido_por),
        )
        .where(AtividadeAnotacaoRevisao.id == anotacao_id)
        .execution_options(populate_existing=True)
    )
    return session.scalar(stmt)


def listar_pops_publicados_com_passos(session: Session, categoria_id: int) -> list[POP]:
    stmt = (
        select(POP)
        .options(selectinload(POP.passos))
        .where(POP.categoria_id == categoria_id, POP.status == StatusPOP.PUBLICADO)
        .order_by(POP.id.asc())
    )
    return list(session.scalars(stmt).all())


def reservar_proximo_numero(session: Session, ano: int) -> int:
    """Incrementa a sequência anual sob bloqueio de linha (FOR UPDATE no PostgreSQL)."""
    sequencia = session.scalar(
        select(SequenciaRelatorioAnual).where(SequenciaRelatorioAnual.ano == ano).with_for_update()
    )
    if sequencia is None:
        sequencia = SequenciaRelatorioAnual(ano=ano, ultimo_numero=0)
        session.add(sequencia)
        session.flush()
    sequencia.ultimo_numero += 1
    session.flush()
    return sequencia.ultimo_numero


def listar_auditorias_paginadas(
    session: Session,
    *,
    usuario_id: int,
    role: Role,
    equipe_ids: set[int],
    filtros: FiltrosAuditoria,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
) -> PaginaResultado[Auditoria]:
    stmt = select(Auditoria).options(
        selectinload(Auditoria.categoria),
        selectinload(Auditoria.filial),
        selectinload(Auditoria.realizado_por),
    )

    alcance = _clausula_alcance(usuario_id=usuario_id, role=role, equipe_ids=equipe_ids)
    if alcance is not None:
        stmt = stmt.where(alcance)
    if filtros.status is not None:
        stmt = stmt.where(Auditoria.status == filtros.status)
    if filtros.filial_id is not None:
        stmt = stmt.where(Auditoria.filial_id == filtros.filial_id)
    if filtros.categoria_id is not None:
        stmt = stmt.where(Auditoria.categoria_id == filtros.categoria_id)
    if filtros.realizado_por_id is not None:
        stmt = stmt.where(Auditoria.realizado_por_id == filtros.realizado_por_id)
    if filtros.busca and filtros.busca.strip():
        padrao = padrao_contem_like(filtros.busca)
        stmt = stmt.where(Auditoria.codigo_relatorio.ilike(padrao, escape=LIKE_ESCAPE_CHAR))

    coluna = _COLUNAS_ORDENAVEIS[filtros.ordenar_por]
    ordem = coluna.asc() if filtros.direcao == "asc" else coluna.desc()
    stmt = stmt.order_by(ordem, Auditoria.id.desc())
    return paginar_consulta(session, stmt, page=page, size=size)


def contar_auditorias_por_status(
    session: Session,
    *,
    usuario_id: int,
    role: Role,
    equipe_ids: set[int],
) -> dict[StatusAuditoria, int]:
    stmt = select(Auditoria.status, func.count(Auditoria.id)).group_by(Auditoria.status)
    alcance = _clausula_alcance(usuario_id=usuario_id, role=role, equipe_ids=equipe_ids)
    if alcance is not None:
        stmt = stmt.where(alcance)
    return {status: int(total) for status, total in session.execute(stmt).all()}
