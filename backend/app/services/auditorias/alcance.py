from sqlalchemy.orm import Session

from app.core.errors import RecursoNaoEncontradoError
from app.domain.enums import Role
from app.domain.policies import exigir_alcance_sobre_auditoria
from app.models.entities import Auditoria, Usuario
from app.repositories.auditorias_repo import buscar_auditoria_completa, buscar_auditoria_resumo
from app.repositories.usuarios_repo import listar_ids_equipe_do_gerente


def _equipe_do_ator(session: Session, ator: Usuario) -> set[int]:
    if ator.role != Role.MANAGER:
        return set()
    return listar_ids_equipe_do_gerente(session, ator.id)


def equipe_do_ator(session: Session, ator: Usuario) -> set[int]:
    """IDs de auditores na equipe do gerente; vazio para outros papéis."""
    return _equipe_do_ator(session, ator)


def carregar_auditoria_resumo_no_alcance(
    session: Session,
    ator: Usuario,
    auditoria_id: int,
) -> Auditoria:
    """Carrega apenas a linha base do relatório e confere o alcance do ator."""
    auditoria = buscar_auditoria_resumo(session, auditoria_id)
    if auditoria is None:
        raise RecursoNaoEncontradoError("Relatório de auditoria não encontrado.")
    equipe_ids = _equipe_do_ator(session, ator)
    exigir_alcance_sobre_auditoria(
        usuario_id=ator.id,
        usuario_role=ator.role,
        equipe_ids=equipe_ids,
        realizado_por_id=auditoria.realizado_por_id,
    )
    return auditoria


def carregar_auditoria_no_alcance(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
) -> tuple[Auditoria, set[int]]:
    """Carrega o relatório e confere o alcance do ator antes de qualquer outra regra."""
    auditoria = buscar_auditoria_completa(session, auditoria_id)
    if auditoria is None:
        raise RecursoNaoEncontradoError("Relatório de auditoria não encontrado.")
    equipe_ids = _equipe_do_ator(session, ator)
    exigir_alcance_sobre_auditoria(
        usuario_id=ator.id,
        usuario_role=ator.role,
        equipe_ids=equipe_ids,
        realizado_por_id=auditoria.realizado_por_id,
    )
    return auditoria, equipe_ids


def recarregar_auditoria_completa(session: Session, auditoria_id: int) -> Auditoria:
    auditoria = buscar_auditoria_completa(session, auditoria_id, populate_existing=True)
    if auditoria is None:  # pragma: no cover - a linha acabou de ser gravada
        raise RecursoNaoEncontradoError("Relatório de auditoria não encontrado.")
    return auditoria
