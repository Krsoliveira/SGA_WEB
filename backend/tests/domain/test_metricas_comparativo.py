from uuid import UUID, uuid4

from app.domain.enums import SituacaoAtividade
from app.domain.metricas.comparativo import (
    classificar_par_atividades,
    montar_itens_comparativo_visita,
    montar_mapa_situacoes_por_uuid,
    reincidencia_para_atividade,
)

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


def test_montar_itens_inclui_lacuna_sem_linha_atual() -> None:
    uid = uuid4()
    mapa = montar_mapa_situacoes_por_uuid([(uid, SituacaoAtividade.IRREGULARIDADE_LEVE)])
    itens = montar_itens_comparativo_visita(atividades_atuais=[], mapa_anterior=mapa)
    assert len(itens) == 1
    assert itens[0].tipo == "lacuna"
    assert itens[0].situacao_anterior == SituacaoAtividade.IRREGULARIDADE_LEVE


def test_reincidencia_para_atividade_avulsa_eh_false() -> None:
    assert (
        reincidencia_para_atividade(
            catalogo_uuid=None,
            situacao_atual=SituacaoAtividade.IRREGULARIDADE_GRAVE,
            nao_realizada_nesta_visita=False,
            mapa_anterior={},
        )
        is False
    )


def test_comparativo_nova_atividade_no_relatorio() -> None:
    evento = classificar_par_atividades(
        catalogo_uuid=UUID_EXEMPLO,
        situacao_anterior=None,
        situacao_atual=SituacaoAtividade.SEM_IRREGULARIDADES,
        nao_realizada_nesta_visita=False,
    )
    assert evento.tipo == "nova_atividade"
    assert evento.reincidencia is False
