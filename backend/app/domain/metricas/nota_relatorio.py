from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.core.errors import RegraDeNegocioError
from app.domain.enums import SituacaoAtividade
from app.domain.metricas.pontuacao import NOTA_MAXIMA, pontuacao_base_ou_erro

NOTA_MINIMA = Decimal("0")
FATOR_DUPLO_XX = Decimal("2")
_UMA_CASA = Decimal("0.1")


@dataclass(frozen=True, slots=True)
class LinhaNota:
    situacao: SituacaoAtividade
    peso: Decimal
    reincidencia: bool = False
    nao_realizada_nesta_visita: bool = False


@dataclass(frozen=True, slots=True)
class DetalheLinhaNota:
    situacao: SituacaoAtividade
    peso: Decimal
    pontuacao_base: Decimal
    contribuicao: Decimal
    penalidade_reincidencia: Decimal
    reincidencia: bool


@dataclass(frozen=True, slots=True)
class ResultadoNotaRelatorio:
    nota_final: Decimal
    soma_pesos: Decimal
    linhas: tuple[DetalheLinhaNota, ...]


def exigir_situacoes_para_nota(situacoes: Sequence[SituacaoAtividade]) -> None:
    """§4.1: nenhuma atividade pode permanecer `PENDENTE` para cálculo da nota."""
    if SituacaoAtividade.PENDENTE in situacoes:
        raise RegraDeNegocioError(
            "Todas as atividades devem estar avaliadas antes do cálculo da nota."
        )


def _contribuicao_linha(
    *,
    pontos: Decimal,
    peso: Decimal,
    reincidencia: bool,
) -> tuple[Decimal, Decimal]:
    contribuicao_base = pontos * peso
    if not reincidencia:
        return contribuicao_base, Decimal("0")
    distancia_maxima = NOTA_MAXIMA - pontos
    penalidade = FATOR_DUPLO_XX * distancia_maxima * peso
    return contribuicao_base - penalidade, penalidade


def _limitar_nota(valor: Decimal) -> Decimal:
    limitado = max(NOTA_MINIMA, min(NOTA_MAXIMA, valor))
    return limitado.quantize(_UMA_CASA, rounding=ROUND_HALF_UP)


def calcular_nota_relatorio(linhas: Sequence[LinhaNota]) -> ResultadoNotaRelatorio:
    """Média ponderada §4.3 com penalidade duplo XX §5.3 nas linhas marcadas."""
    avaliadas = [linha for linha in linhas if not linha.nao_realizada_nesta_visita]
    if not avaliadas:
        raise RegraDeNegocioError(
            "Não há atividades elegíveis para o cálculo da nota neste relatório."
        )

    exigir_situacoes_para_nota([linha.situacao for linha in avaliadas])

    detalhes: list[DetalheLinhaNota] = []
    soma_contribuicoes = Decimal("0")
    soma_pesos = Decimal("0")

    for linha in avaliadas:
        if linha.peso <= Decimal("0"):
            raise RegraDeNegocioError("O peso da atividade deve ser maior que zero.")
        pontos = pontuacao_base_ou_erro(linha.situacao)
        contribuicao, penalidade = _contribuicao_linha(
            pontos=pontos, peso=linha.peso, reincidencia=linha.reincidencia
        )
        detalhes.append(
            DetalheLinhaNota(
                situacao=linha.situacao,
                peso=linha.peso,
                pontuacao_base=pontos,
                contribuicao=contribuicao,
                penalidade_reincidencia=penalidade,
                reincidencia=linha.reincidencia,
            )
        )
        soma_contribuicoes += contribuicao
        soma_pesos += linha.peso

    nota_bruta = soma_contribuicoes / soma_pesos
    return ResultadoNotaRelatorio(
        nota_final=_limitar_nota(nota_bruta),
        soma_pesos=soma_pesos,
        linhas=tuple(detalhes),
    )
