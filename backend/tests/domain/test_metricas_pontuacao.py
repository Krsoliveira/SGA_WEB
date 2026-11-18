from decimal import Decimal

import pytest

from app.core.errors import RegraDeNegocioError
from app.domain.enums import SituacaoAtividade
from app.domain.metricas.pontuacao import pontuacao_base, pontuacao_base_ou_erro


@pytest.mark.parametrize(
    ("situacao", "esperado"),
    [
        (SituacaoAtividade.SEM_IRREGULARIDADES, Decimal("5")),
        (SituacaoAtividade.SEM_IRREGULARIDADES_COM_RESSALVA, Decimal("4")),
        (SituacaoAtividade.IRREGULARIDADE_LEVE, Decimal("3")),
        (SituacaoAtividade.IRREGULARIDADE_GRAVE, Decimal("1")),
        (SituacaoAtividade.FRAUDE, Decimal("0")),
        (SituacaoAtividade.PENDENTE, None),
    ],
)
def test_pontuacao_base_tabela_spec(situacao: SituacaoAtividade, esperado: Decimal | None) -> None:
    assert pontuacao_base(situacao) == esperado


def test_pontuacao_base_ou_erro_recusa_pendente() -> None:
    with pytest.raises(RegraDeNegocioError):
        pontuacao_base_ou_erro(SituacaoAtividade.PENDENTE)
