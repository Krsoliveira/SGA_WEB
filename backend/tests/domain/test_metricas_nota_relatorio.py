from decimal import Decimal

import pytest

from app.core.errors import RegraDeNegocioError
from app.domain.enums import SituacaoAtividade
from app.domain.metricas.nota_relatorio import LinhaNota, calcular_nota_relatorio


def test_nota_media_ponderada_sem_reincidencia() -> None:
    linhas = [
        LinhaNota(SituacaoAtividade.SEM_IRREGULARIDADES, Decimal("1")),
        LinhaNota(SituacaoAtividade.IRREGULARIDADE_LEVE, Decimal("1")),
    ]
    resultado = calcular_nota_relatorio(linhas)
    assert resultado.nota_final == Decimal("4.0")
    assert resultado.soma_pesos == Decimal("2")


def test_nota_ignora_nao_realizada_nesta_visita() -> None:
    linhas = [
        LinhaNota(
            SituacaoAtividade.IRREGULARIDADE_GRAVE, Decimal("1"), nao_realizada_nesta_visita=True
        ),
        LinhaNota(SituacaoAtividade.SEM_IRREGULARIDADES, Decimal("1")),
    ]
    resultado = calcular_nota_relatorio(linhas)
    assert resultado.nota_final == Decimal("5.0")


def test_nota_aplica_duplo_xx() -> None:
    linhas = [
        LinhaNota(
            SituacaoAtividade.IRREGULARIDADE_LEVE,
            Decimal("1"),
            reincidencia=True,
        ),
    ]
    resultado = calcular_nota_relatorio(linhas)
    # base 3; penal = 2*(5-3)=4; contrib = 3-4 = -1 → nota limitada a 0
    assert resultado.nota_final == Decimal("0.0")
    assert resultado.linhas[0].penalidade_reincidencia == Decimal("4")


def test_nota_recusa_pendente() -> None:
    with pytest.raises(RegraDeNegocioError):
        calcular_nota_relatorio([LinhaNota(SituacaoAtividade.PENDENTE, Decimal("1"))])


def test_nota_sem_linhas_elegiveis() -> None:
    with pytest.raises(RegraDeNegocioError):
        calcular_nota_relatorio(
            [
                LinhaNota(
                    SituacaoAtividade.SEM_IRREGULARIDADES,
                    Decimal("1"),
                    nao_realizada_nesta_visita=True,
                )
            ]
        )
