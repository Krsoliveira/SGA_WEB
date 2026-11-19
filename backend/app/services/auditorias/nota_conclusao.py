from decimal import Decimal
from typing import Any

from app.domain.metricas.nota_snapshot import calcular_nota_de_atividades, serializar_resultado_nota
from app.models.entities import Auditoria


def calcular_nota_para_auditoria(auditoria: Auditoria) -> tuple[Decimal, dict[str, Any]]:
    """Calcula nota 0–5 e devolve snapshot auditável (§4.3–4.5)."""
    resultado = calcular_nota_de_atividades(
        situacoes=[atividade.situacao for atividade in auditoria.atividades],
        pesos_catalogo=[atividade.peso_catalogo for atividade in auditoria.atividades],
        flags_nao_realizada=[
            atividade.nao_realizada_nesta_visita for atividade in auditoria.atividades
        ],
    )
    return resultado.nota_final, serializar_resultado_nota(resultado)


def aplicar_snapshot_nota_na_auditoria(auditoria: Auditoria) -> None:
    nota_final, detalhe = calcular_nota_para_auditoria(auditoria)
    auditoria.nota_final = nota_final
    auditoria.nota_calculo_detalhe = detalhe
