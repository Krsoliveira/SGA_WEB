from typing import Any

from sqlalchemy.orm import Session

from app.models.entities import TrilhaAuditoria


def registrar_trilha_auditoria(
    session: Session,
    *,
    entidade: str,
    entidade_id: int,
    acao: str,
    ator_id: int | None,
    detalhes: dict[str, Any] | None = None,
) -> TrilhaAuditoria:
    """Adiciona evento append-only de auditoria à transação corrente."""
    registro = TrilhaAuditoria(
        entidade=entidade,
        entidade_id=entidade_id,
        acao=acao,
        ator_id=ator_id,
        detalhes=detalhes,
    )
    session.add(registro)
    return registro

