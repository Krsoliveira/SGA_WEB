from dataclasses import dataclass
from uuid import UUID

from app.domain.enums import SituacaoAtividade
from app.domain.metricas.reincidencia import detectar_reincidencia


@dataclass(frozen=True, slots=True)
class EventoComparativo:
    catalogo_uuid: UUID
    tipo: str
    reincidencia: bool = False


def classificar_par_atividades(
    *,
    catalogo_uuid: UUID,
    situacao_anterior: SituacaoAtividade | None,
    situacao_atual: SituacaoAtividade | None,
    nao_realizada_nesta_visita: bool,
) -> EventoComparativo:
    """Classifica emparelhamento A↔A, lacuna (§5.2) ou primeira ocorrência na unidade."""
    if nao_realizada_nesta_visita:
        return EventoComparativo(catalogo_uuid=catalogo_uuid, tipo="lacuna", reincidencia=False)

    if situacao_anterior is None and situacao_atual is not None:
        return EventoComparativo(
            catalogo_uuid=catalogo_uuid, tipo="nova_atividade", reincidencia=False
        )

    if situacao_anterior is not None and situacao_atual is None:
        return EventoComparativo(catalogo_uuid=catalogo_uuid, tipo="lacuna", reincidencia=False)

    if situacao_anterior is None or situacao_atual is None:
        return EventoComparativo(catalogo_uuid=catalogo_uuid, tipo="indefinido", reincidencia=False)

    reincidencia = detectar_reincidencia(situacao_anterior, situacao_atual)
    return EventoComparativo(catalogo_uuid=catalogo_uuid, tipo="par", reincidencia=reincidencia)
