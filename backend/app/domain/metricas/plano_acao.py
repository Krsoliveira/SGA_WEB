from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from app.core.errors import RegraDeNegocioError
from app.domain.enums import SITUACOES_QUE_EXIGEM_PLANO_ACAO, SituacaoAtividade


@dataclass(frozen=True, slots=True)
class DadosPlanoAcao:
    descricao_acoes: str | None
    prazo_alvo: date | None
    responsavel: str | None


def exige_plano_acao(situacoes: Sequence[SituacaoAtividade]) -> bool:
    """Gatilho §3.1 da spec: ao menos uma situação que exige correção formal."""
    return any(situacao in SITUACOES_QUE_EXIGEM_PLANO_ACAO for situacao in situacoes)


def validar_plano_acao_obrigatorio(
    situacoes: Sequence[SituacaoAtividade],
    plano: DadosPlanoAcao,
) -> None:
    """Valida campos mínimos do plano quando o gatilho está ativo (§3.2)."""
    if not exige_plano_acao(situacoes):
        return

    descricao = (plano.descricao_acoes or "").strip()
    responsavel = (plano.responsavel or "").strip()
    if not descricao:
        raise RegraDeNegocioError(
            "O plano de ação é obrigatório: informe 'descricao_acoes' com as ações comprometidas."
        )
    if plano.prazo_alvo is None:
        raise RegraDeNegocioError("O plano de ação é obrigatório: informe 'prazo_alvo'.")
    if not responsavel:
        raise RegraDeNegocioError("O plano de ação é obrigatório: informe 'responsavel'.")
