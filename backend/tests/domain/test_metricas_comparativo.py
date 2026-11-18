from uuid import UUID

from app.domain.enums import SituacaoAtividade
from app.domain.metricas.comparativo import classificar_par_atividades

UUID_EXEMPLO = UUID("01234567-89ab-7def-8123-456789abcdef")


def test_comparativo_lacuna_nao_realizada() -> None:
    evento = classificar_par_atividades(
        catalogo_uuid=UUID_EXEMPLO,
        situacao_anterior=SituacaoAtividade.IRREGULARIDADE_LEVE,
        situacao_atual=SituacaoAtividade.SEM_IRREGULARIDADES,
        nao_realizada_nesta_visita=True,
    )
    assert evento.tipo == "lacuna"
    assert evento.reincidencia is False


def test_comparativo_par_com_reincidencia() -> None:
    evento = classificar_par_atividades(
        catalogo_uuid=UUID_EXEMPLO,
        situacao_anterior=SituacaoAtividade.IRREGULARIDADE_LEVE,
        situacao_atual=SituacaoAtividade.IRREGULARIDADE_GRAVE,
        nao_realizada_nesta_visita=False,
    )
    assert evento.tipo == "par"
    assert evento.reincidencia is True


def test_comparativo_nova_atividade_no_relatorio() -> None:
    evento = classificar_par_atividades(
        catalogo_uuid=UUID_EXEMPLO,
        situacao_anterior=None,
        situacao_atual=SituacaoAtividade.SEM_IRREGULARIDADES,
        nao_realizada_nesta_visita=False,
    )
    assert evento.tipo == "nova_atividade"
    assert evento.reincidencia is False
