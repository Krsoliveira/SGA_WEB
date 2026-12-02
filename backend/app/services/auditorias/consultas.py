from sqlalchemy.orm import Session

from app.domain.enums import StatusAuditoria
from app.models.entities import Auditoria, Usuario
from app.repositories.auditorias_repo import (
    FiltrosAuditoria,
    contar_auditorias_por_status,
    listar_auditorias_paginadas,
)
from app.repositories.gestao_siai_repo import (
    contar_pendencias_abertas,
    somar_total_recuperado,
)
from app.repositories.query_utils import DEFAULT_PAGE_SIZE, PaginaResultado
from app.schemas.auditorias import DashboardResumoOutput
from app.services.auditorias.alcance import carregar_auditoria_no_alcance, equipe_do_ator


def listar_auditorias(
    session: Session,
    *,
    ator: Usuario,
    filtros: FiltrosAuditoria,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
) -> PaginaResultado[Auditoria]:
    return listar_auditorias_paginadas(
        session,
        usuario_id=ator.id,
        role=ator.role,
        equipe_ids=equipe_do_ator(session, ator),
        filtros=filtros,
        page=page,
        size=size,
    )


def resumir_dashboard(session: Session, *, ator: Usuario) -> DashboardResumoOutput:
    equipe_ids = equipe_do_ator(session, ator)
    contagens = contar_auditorias_por_status(
        session,
        usuario_id=ator.id,
        role=ator.role,
        equipe_ids=equipe_ids,
    )
    pendencias_abertas = contar_pendencias_abertas(
        session,
        usuario_id=ator.id,
        role=ator.role,
        equipe_ids=equipe_ids,
    )
    total_recuperado = somar_total_recuperado(
        session,
        usuario_id=ator.id,
        role=ator.role,
        equipe_ids=equipe_ids,
    )
    return DashboardResumoOutput(
        total=sum(contagens.values()),
        em_elaboracao=contagens.get(StatusAuditoria.EM_ELABORACAO, 0),
        pendente_revisao=contagens.get(StatusAuditoria.PENDENTE_REVISAO, 0),
        aprovado=contagens.get(StatusAuditoria.APROVADO, 0),
        concluido=contagens.get(StatusAuditoria.CONCLUIDO, 0),
        pendencias_abertas=pendencias_abertas,
        total_recuperado=total_recuperado,
    )


def obter_auditoria(session: Session, *, ator: Usuario, auditoria_id: int) -> Auditoria:
    auditoria, _ = carregar_auditoria_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    return auditoria
