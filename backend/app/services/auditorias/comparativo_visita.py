from uuid import UUID

from sqlalchemy.orm import Session

from app.domain.enums import SituacaoAtividade
from app.domain.metricas.comparativo import (
    ItemComparativoVisita,
    montar_itens_comparativo_visita,
    montar_mapa_situacoes_por_uuid,
)
from app.models.entities import AtividadeAuditoria, Auditoria, Usuario
from app.repositories.auditorias_repo import buscar_ultima_auditoria_concluida_da_filial
from app.services.auditorias.alcance import carregar_auditoria_no_alcance


def _mapa_situacoes_catalogo(atividades: list[AtividadeAuditoria]) -> dict[UUID, SituacaoAtividade]:
    linhas: list[tuple[UUID, SituacaoAtividade]] = []
    for atividade in atividades:
        if atividade.catalogo_atividade_uuid is None:
            continue
        linhas.append((atividade.catalogo_atividade_uuid, atividade.situacao))
    return montar_mapa_situacoes_por_uuid(linhas)


def carregar_contexto_comparativo(
    session: Session,
    auditoria: Auditoria,
) -> tuple[Auditoria | None, dict[UUID, SituacaoAtividade]]:
    anterior = buscar_ultima_auditoria_concluida_da_filial(
        session,
        filial_id=auditoria.filial_id,
        excluir_auditoria_id=auditoria.id,
    )
    if anterior is None:
        return None, {}
    return anterior, _mapa_situacoes_catalogo(anterior.atividades)


def montar_comparativo_da_auditoria(
    auditoria: Auditoria,
    *,
    mapa_anterior: dict[UUID, SituacaoAtividade],
) -> tuple[ItemComparativoVisita, ...]:
    atividades_atuais = [
        (
            atividade.catalogo_atividade_uuid,
            atividade.situacao,
            atividade.nao_realizada_nesta_visita,
        )
        for atividade in auditoria.atividades
    ]
    return montar_itens_comparativo_visita(
        atividades_atuais=atividades_atuais,
        mapa_anterior=mapa_anterior,
    )


def obter_comparativo_visita(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
) -> tuple[Auditoria, Auditoria | None, tuple[ItemComparativoVisita, ...]]:
    auditoria, _ = carregar_auditoria_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    anterior, mapa_anterior = carregar_contexto_comparativo(session, auditoria)
    itens = montar_comparativo_da_auditoria(auditoria, mapa_anterior=mapa_anterior)
    return auditoria, anterior, itens
