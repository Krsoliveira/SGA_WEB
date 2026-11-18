from datetime import date

import pytest

from app.core.errors import RegraDeNegocioError
from app.domain.enums import SituacaoAtividade
from app.domain.metricas.plano_acao import (
    DadosPlanoAcao,
    exige_plano_acao,
    validar_plano_acao_obrigatorio,
)


def test_exige_plano_acao_quando_ha_irregularidade() -> None:
    situacoes = [
        SituacaoAtividade.SEM_IRREGULARIDADES,
        SituacaoAtividade.IRREGULARIDADE_LEVE,
    ]
    assert exige_plano_acao(situacoes) is True
    assert exige_plano_acao([SituacaoAtividade.SEM_IRREGULARIDADES]) is False


def test_validar_plano_acao_campos_obrigatorios() -> None:
    situacoes = [SituacaoAtividade.FRAUDE]
    plano_vazio = DadosPlanoAcao(descricao_acoes=None, prazo_alvo=None, responsavel=None)
    with pytest.raises(RegraDeNegocioError):
        validar_plano_acao_obrigatorio(situacoes, plano_vazio)

    plano_ok = DadosPlanoAcao(
        descricao_acoes="Corrigir divergência",
        prazo_alvo=date(2026, 12, 1),
        responsavel="Equipe local",
    )
    validar_plano_acao_obrigatorio(situacoes, plano_ok)


def test_validar_plano_acao_ignora_quando_nao_exige() -> None:
    validar_plano_acao_obrigatorio(
        [SituacaoAtividade.SEM_IRREGULARIDADES],
        DadosPlanoAcao(None, None, None),
    )
