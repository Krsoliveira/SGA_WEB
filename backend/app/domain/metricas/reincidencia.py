from app.domain.enums import SituacaoAtividade

SITUACOES_COMPARAVEIS: frozenset[SituacaoAtividade] = frozenset(
    {
        SituacaoAtividade.SEM_IRREGULARIDADES_COM_RESSALVA,
        SituacaoAtividade.IRREGULARIDADE_LEVE,
        SituacaoAtividade.IRREGULARIDADE_GRAVE,
        SituacaoAtividade.FRAUDE,
    }
)

_ORDEM_SEVERIDADE: dict[SituacaoAtividade, int] = {
    SituacaoAtividade.SEM_IRREGULARIDADES_COM_RESSALVA: 1,
    SituacaoAtividade.IRREGULARIDADE_LEVE: 2,
    SituacaoAtividade.IRREGULARIDADE_GRAVE: 3,
    SituacaoAtividade.FRAUDE: 4,
}


def eh_situacao_comparavel(situacao: SituacaoAtividade) -> bool:
    return situacao in SITUACOES_COMPARAVEIS


def detectar_reincidencia(
    situacao_anterior: SituacaoAtividade,
    situacao_atual: SituacaoAtividade,
) -> bool:
    """§5.3: reincidência quando ambas no conjunto comparável e severidade atual ≥ anterior."""
    if not eh_situacao_comparavel(situacao_anterior) or not eh_situacao_comparavel(situacao_atual):
        return False
    return _ORDEM_SEVERIDADE[situacao_atual] >= _ORDEM_SEVERIDADE[situacao_anterior]
