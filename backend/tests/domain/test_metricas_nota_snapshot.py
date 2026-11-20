from decimal import Decimal

from app.domain.enums import SituacaoAtividade
from app.domain.metricas.nota_snapshot import calcular_nota_de_atividades


def test_peso_padrao_para_atividade_sem_catalogo() -> None:
    resultado = calcular_nota_de_atividades(
        situacoes=[SituacaoAtividade.SEM_IRREGULARIDADES],
        pesos_catalogo=[None],
        flags_nao_realizada=[False],
    )
    assert resultado.nota_final == Decimal("5.0")
