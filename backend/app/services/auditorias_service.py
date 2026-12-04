"""Fachada pública dos casos de uso de auditorias (R2: implementação em app.services.auditorias)."""

from app.repositories.auditorias_repo import (
    CampoOrdenacao,
    DirecaoOrdenacao,
    FiltrosAuditoria,
)
from app.services.auditorias.alcance import (
    carregar_auditoria_no_alcance,
    carregar_auditoria_resumo_no_alcance,
)
from app.services.auditorias.anotacoes import (
    criar_anotacao_revisao,
    listar_anotacoes_atividade,
    marcar_anotacao_lida,
    responder_anotacao_revisao,
    sanar_anotacao_revisao,
)
from app.services.auditorias.atividades import (
    atualizar_atividade,
    criar_atividade,
    obter_historico_visitas_atividade,
    remover_atividade,
)
from app.services.auditorias.catalogo_relatorio import (
    incluir_atividade_do_catalogo,
    listar_catalogo_nao_vinculado_a_filial,
)
from app.services.auditorias.comparativo_visita import obter_comparativo_visita
from app.services.auditorias.consultas import listar_auditorias, obter_auditoria, resumir_dashboard
from app.services.auditorias.plano_acao import atualizar_plano_acao
from app.services.auditorias.relatorio import atualizar_auditoria, criar_auditoria
from app.services.auditorias.workflow import (
    aprovar_auditoria,
    concluir_auditoria,
    rejeitar_auditoria,
    submeter_auditoria,
)

__all__ = [
    "CampoOrdenacao",
    "DirecaoOrdenacao",
    "FiltrosAuditoria",
    "aprovar_auditoria",
    "atualizar_atividade",
    "atualizar_auditoria",
    "atualizar_plano_acao",
    "carregar_auditoria_no_alcance",
    "carregar_auditoria_resumo_no_alcance",
    "concluir_auditoria",
    "criar_anotacao_revisao",
    "criar_atividade",
    "criar_auditoria",
    "incluir_atividade_do_catalogo",
    "listar_anotacoes_atividade",
    "listar_auditorias",
    "listar_catalogo_nao_vinculado_a_filial",
    "marcar_anotacao_lida",
    "obter_auditoria",
    "obter_comparativo_visita",
    "obter_historico_visitas_atividade",
    "rejeitar_auditoria",
    "remover_atividade",
    "responder_anotacao_revisao",
    "resumir_dashboard",
    "sanar_anotacao_revisao",
    "submeter_auditoria",
]
