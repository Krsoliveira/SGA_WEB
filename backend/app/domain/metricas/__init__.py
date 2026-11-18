"""Cálculos puros de métricas (nota, plano de ação, comparativo, reincidência)."""

from app.domain.metricas.comparativo import EventoComparativo, classificar_par_atividades
from app.domain.metricas.nota_relatorio import (
    LinhaNota,
    ResultadoNotaRelatorio,
    calcular_nota_relatorio,
    exigir_situacoes_para_nota,
)
from app.domain.metricas.plano_acao import (
    DadosPlanoAcao,
    exige_plano_acao,
    validar_plano_acao_obrigatorio,
)
from app.domain.metricas.pontuacao import pontuacao_base, pontuacao_base_ou_erro
from app.domain.metricas.reincidencia import detectar_reincidencia, eh_situacao_comparavel

__all__ = [
    "DadosPlanoAcao",
    "EventoComparativo",
    "LinhaNota",
    "ResultadoNotaRelatorio",
    "calcular_nota_relatorio",
    "classificar_par_atividades",
    "detectar_reincidencia",
    "eh_situacao_comparavel",
    "exige_plano_acao",
    "exigir_situacoes_para_nota",
    "pontuacao_base",
    "pontuacao_base_ou_erro",
    "validar_plano_acao_obrigatorio",
]
