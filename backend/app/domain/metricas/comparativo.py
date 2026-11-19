from collections.abc import Sequence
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


@dataclass(frozen=True, slots=True)
class ItemComparativoVisita:
    catalogo_uuid: UUID
    tipo: str
    reincidencia: bool
    situacao_anterior: SituacaoAtividade | None = None
    situacao_atual: SituacaoAtividade | None = None
    nao_realizada_nesta_visita: bool = False


def montar_mapa_situacoes_por_uuid(
    linhas: Sequence[tuple[UUID, SituacaoAtividade]],
) -> dict[UUID, SituacaoAtividade]:
    return dict(linhas)


def reincidencia_para_atividade(
    *,
    catalogo_uuid: UUID | None,
    situacao_atual: SituacaoAtividade,
    nao_realizada_nesta_visita: bool,
    mapa_anterior: dict[UUID, SituacaoAtividade],
) -> bool:
    """Indica se a linha atual deve receber penalidade duplo XX na nota (§5.3)."""
    if catalogo_uuid is None:
        return False
    evento = classificar_par_atividades(
        catalogo_uuid=catalogo_uuid,
        situacao_anterior=mapa_anterior.get(catalogo_uuid),
        situacao_atual=situacao_atual,
        nao_realizada_nesta_visita=nao_realizada_nesta_visita,
    )
    return evento.reincidencia


def montar_itens_comparativo_visita(
    *,
    atividades_atuais: Sequence[tuple[UUID | None, SituacaoAtividade, bool]],
    mapa_anterior: dict[UUID, SituacaoAtividade],
) -> tuple[ItemComparativoVisita, ...]:
    """Monta visão comparativa atual vs última visita concluída (§5.1–5.2)."""
    vistos: set[UUID] = set()
    itens: list[ItemComparativoVisita] = []
    for catalogo_uuid, situacao_atual, nao_realizada in atividades_atuais:
        if catalogo_uuid is None:
            continue
        vistos.add(catalogo_uuid)
        situacao_anterior = mapa_anterior.get(catalogo_uuid)
        evento = classificar_par_atividades(
            catalogo_uuid=catalogo_uuid,
            situacao_anterior=situacao_anterior,
            situacao_atual=situacao_atual,
            nao_realizada_nesta_visita=nao_realizada,
        )
        itens.append(
            ItemComparativoVisita(
                catalogo_uuid=catalogo_uuid,
                tipo=evento.tipo,
                reincidencia=evento.reincidencia,
                situacao_anterior=situacao_anterior,
                situacao_atual=None if nao_realizada else situacao_atual,
                nao_realizada_nesta_visita=nao_realizada,
            )
        )
    for catalogo_uuid, situacao_anterior in mapa_anterior.items():
        if catalogo_uuid in vistos:
            continue
        itens.append(
            ItemComparativoVisita(
                catalogo_uuid=catalogo_uuid,
                tipo="lacuna",
                reincidencia=False,
                situacao_anterior=situacao_anterior,
                situacao_atual=None,
                nao_realizada_nesta_visita=False,
            )
        )
    itens.sort(key=lambda item: str(item.catalogo_uuid))
    return tuple(itens)
