import pytest

from app.domain.enums import SituacaoAtividade
from app.domain.metricas.reincidencia import detectar_reincidencia


@pytest.mark.parametrize(
    ("anterior", "atual", "esperado"),
    [
        (
            SituacaoAtividade.SEM_IRREGULARIDADES_COM_RESSALVA,
            SituacaoAtividade.SEM_IRREGULARIDADES_COM_RESSALVA,
            True,
        ),
        (
            SituacaoAtividade.IRREGULARIDADE_LEVE,
            SituacaoAtividade.IRREGULARIDADE_GRAVE,
            True,
        ),
        (
            SituacaoAtividade.IRREGULARIDADE_GRAVE,
            SituacaoAtividade.IRREGULARIDADE_LEVE,
            False,
        ),
        (
            SituacaoAtividade.IRREGULARIDADE_GRAVE,
            SituacaoAtividade.SEM_IRREGULARIDADES,
            False,
        ),
        (
            SituacaoAtividade.FRAUDE,
            SituacaoAtividade.IRREGULARIDADE_GRAVE,
            False,
        ),
        (
            SituacaoAtividade.FRAUDE,
            SituacaoAtividade.FRAUDE,
            True,
        ),
        (
            SituacaoAtividade.SEM_IRREGULARIDADES,
            SituacaoAtividade.IRREGULARIDADE_LEVE,
            False,
        ),
    ],
)
def test_matriz_reincidencia_spec(
    anterior: SituacaoAtividade,
    atual: SituacaoAtividade,
    esperado: bool,
) -> None:
    assert detectar_reincidencia(anterior, atual) is esperado
