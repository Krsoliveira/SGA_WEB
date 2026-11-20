"""Montagem de entradas e serialização auditável do cálculo da nota."""

from collections.abc import Sequence
from decimal import Decimal
from typing import Any

from app.domain.enums import SituacaoAtividade
from app.domain.metricas.nota_relatorio import (
    DetalheLinhaNota,
    LinhaNota,
    ResultadoNotaRelatorio,
    calcular_nota_relatorio,
)

PESO_PADRAO_ATIVIDADE_AVULSA = Decimal("1.0")


def montar_linhas_nota_de_atividades(
    *,
    situacoes: Sequence[SituacaoAtividade],
    pesos_catalogo: Sequence[Decimal | None],
    flags_nao_realizada: Sequence[bool],
    flags_reincidencia: Sequence[bool] | None = None,
) -> list[LinhaNota]:
    if not (len(situacoes) == len(pesos_catalogo) == len(flags_nao_realizada)):
        msg = "Listas de atividades incompatíveis para o cálculo da nota."
        raise ValueError(msg)
    reincidencias = flags_reincidencia or [False] * len(situacoes)
    if len(reincidencias) != len(situacoes):
        raise ValueError(msg)
    linhas: list[LinhaNota] = []
    for situacao, peso_bruto, nao_realizada, reincidencia in zip(
        situacoes, pesos_catalogo, flags_nao_realizada, reincidencias, strict=True
    ):
        peso = peso_bruto if peso_bruto is not None else PESO_PADRAO_ATIVIDADE_AVULSA
        linhas.append(
            LinhaNota(
                situacao=situacao,
                peso=peso,
                reincidencia=reincidencia,
                nao_realizada_nesta_visita=nao_realizada,
            )
        )
    return linhas


def calcular_nota_de_atividades(
    *,
    situacoes: Sequence[SituacaoAtividade],
    pesos_catalogo: Sequence[Decimal | None],
    flags_nao_realizada: Sequence[bool],
    flags_reincidencia: Sequence[bool] | None = None,
) -> ResultadoNotaRelatorio:
    linhas = montar_linhas_nota_de_atividades(
        situacoes=situacoes,
        pesos_catalogo=pesos_catalogo,
        flags_nao_realizada=flags_nao_realizada,
        flags_reincidencia=flags_reincidencia,
    )
    return calcular_nota_relatorio(linhas)


def serializar_resultado_nota(resultado: ResultadoNotaRelatorio) -> dict[str, Any]:
    return {
        "nota_final": str(resultado.nota_final),
        "soma_pesos": str(resultado.soma_pesos),
        "linhas": [_serializar_linha(linha) for linha in resultado.linhas],
    }


def _serializar_linha(linha: DetalheLinhaNota) -> dict[str, str | bool]:
    return {
        "situacao": linha.situacao.value,
        "peso": str(linha.peso),
        "pontuacao_base": str(linha.pontuacao_base),
        "contribuicao": str(linha.contribuicao),
        "penalidade_reincidencia": str(linha.penalidade_reincidencia),
        "reincidencia": linha.reincidencia,
    }
