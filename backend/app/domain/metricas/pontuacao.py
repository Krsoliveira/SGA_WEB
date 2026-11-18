from decimal import Decimal

from app.core.errors import RegraDeNegocioError
from app.domain.enums import SituacaoAtividade

NOTA_MAXIMA = Decimal("5")

_PONTOS_POR_SITUACAO: dict[SituacaoAtividade, Decimal] = {
    SituacaoAtividade.SEM_IRREGULARIDADES: Decimal("5"),
    SituacaoAtividade.SEM_IRREGULARIDADES_COM_RESSALVA: Decimal("4"),
    SituacaoAtividade.IRREGULARIDADE_LEVE: Decimal("3"),
    SituacaoAtividade.IRREGULARIDADE_GRAVE: Decimal("1"),
    SituacaoAtividade.FRAUDE: Decimal("0"),
}


def pontuacao_base(situacao: SituacaoAtividade) -> Decimal | None:
    """Retorna pontos 0–5 para situações definitivas; `None` para `PENDENTE`."""
    if situacao == SituacaoAtividade.PENDENTE:
        return None
    return _PONTOS_POR_SITUACAO[situacao]


def pontuacao_base_ou_erro(situacao: SituacaoAtividade) -> Decimal:
    pontos = pontuacao_base(situacao)
    if pontos is None:
        msg = "Atividades pendentes não participam do cálculo da nota."
        raise RegraDeNegocioError(msg)
    return pontos
