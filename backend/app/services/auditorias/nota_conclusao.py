from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.domain.enums import SituacaoAtividade
from app.domain.metricas.comparativo import reincidencia_para_atividade
from app.domain.metricas.nota_snapshot import calcular_nota_de_atividades, serializar_resultado_nota
from app.models.entities import Auditoria
from app.services.auditorias.comparativo_visita import carregar_contexto_comparativo


def calcular_nota_para_auditoria(
    auditoria: Auditoria,
    *,
    mapa_anterior: dict[UUID, SituacaoAtividade],
) -> tuple[Decimal, dict[str, Any]]:
    """Calcula nota 0–5 e devolve snapshot auditável (§4.3–4.5 + §5.3)."""
    flags_reincidencia = [
        reincidencia_para_atividade(
            catalogo_uuid=atividade.catalogo_atividade_uuid,
            situacao_atual=atividade.situacao,
            nao_realizada_nesta_visita=atividade.nao_realizada_nesta_visita,
            mapa_anterior=mapa_anterior,
        )
        for atividade in auditoria.atividades
    ]
    resultado = calcular_nota_de_atividades(
        situacoes=[atividade.situacao for atividade in auditoria.atividades],
        pesos_catalogo=[atividade.peso_catalogo for atividade in auditoria.atividades],
        flags_nao_realizada=[
            atividade.nao_realizada_nesta_visita for atividade in auditoria.atividades
        ],
        flags_reincidencia=flags_reincidencia,
    )
    return resultado.nota_final, serializar_resultado_nota(resultado)


def aplicar_snapshot_nota_na_auditoria(session: Session, auditoria: Auditoria) -> None:
    _, mapa_anterior = carregar_contexto_comparativo(session, auditoria)
    nota_final, detalhe = calcular_nota_para_auditoria(auditoria, mapa_anterior=mapa_anterior)
    auditoria.nota_final = nota_final
    auditoria.nota_calculo_detalhe = detalhe
