from sqlalchemy.orm import Session

from app.domain.metricas.plano_acao import DadosPlanoAcao, validar_plano_acao_obrigatorio
from app.domain.policies import exigir_auditoria_em_elaboracao
from app.models.base import utc_now
from app.models.entities import Auditoria, Usuario
from app.repositories.trilha_repo import registrar_trilha_auditoria
from app.schemas.auditorias import PlanoAcaoUpdateRequest
from app.services.auditorias.alcance import (
    carregar_auditoria_resumo_no_alcance,
    recarregar_auditoria_completa,
)


def _dados_plano_da_auditoria(auditoria: Auditoria) -> DadosPlanoAcao:
    return DadosPlanoAcao(
        descricao_acoes=auditoria.plano_descricao_acoes,
        prazo_alvo=auditoria.plano_prazo_alvo,
        responsavel=auditoria.plano_responsavel,
    )


def validar_plano_acao_para_transicao(auditoria: Auditoria) -> None:
    """§3.2: bloqueia submissão/conclusão quando o gatilho está ativo e o plano está incompleto."""
    validar_plano_acao_obrigatorio(
        [atividade.situacao for atividade in auditoria.atividades],
        _dados_plano_da_auditoria(auditoria),
    )


def atualizar_plano_acao(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    dados: PlanoAcaoUpdateRequest,
) -> Auditoria:
    auditoria = carregar_auditoria_resumo_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    exigir_auditoria_em_elaboracao(auditoria.status)

    auditoria.plano_descricao_acoes = dados.descricao_acoes.strip()
    auditoria.plano_prazo_alvo = dados.prazo_alvo
    auditoria.plano_responsavel = dados.responsavel.strip()
    auditoria.atualizado_em = utc_now()
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="Auditoria",
        entidade_id=auditoria.id,
        acao="ATUALIZAR_PLANO_ACAO",
        ator_id=ator.id,
    )
    session.commit()
    return recarregar_auditoria_completa(session, auditoria.id)
