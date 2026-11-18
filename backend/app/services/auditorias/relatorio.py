from sqlalchemy.orm import Session

from app.core.errors import RecursoNaoEncontradoError, RegraDeNegocioError
from app.domain.enums import SituacaoAtividade, StatusAuditoria
from app.domain.policies import exigir_alcance_sobre_auditoria, exigir_auditoria_em_elaboracao
from app.models.base import utc_now
from app.models.entities import POP, AtividadeAuditoria, Auditoria, Usuario
from app.repositories.auditorias_repo import (
    listar_pops_publicados_com_passos,
    reservar_proximo_numero,
)
from app.repositories.cadastros_repo import buscar_categoria_por_id, buscar_filial_por_id
from app.repositories.trilha_repo import registrar_trilha_auditoria
from app.repositories.usuarios_repo import buscar_usuario_por_id
from app.schemas.auditorias import AuditoriaCreateRequest, AuditoriaUpdateRequest
from app.services.auditorias.alcance import (
    carregar_auditoria_no_alcance,
    equipe_do_ator,
    recarregar_auditoria_completa,
)

FORMATO_CODIGO_RELATORIO = "{ano}.{sequencial:04d}"


def _montar_atividade_a_partir_do_pop(pop: POP) -> AtividadeAuditoria:
    procedimento = "\n".join(passo.conteudo for passo in pop.passos)
    return AtividadeAuditoria(
        pop_origem_id=pop.id,
        atividade_desc=pop.titulo[:300],
        testes_realizados=procedimento or None,
        situacao=SituacaoAtividade.PENDENTE,
    )


def criar_auditoria(
    session: Session,
    *,
    ator: Usuario,
    dados: AuditoriaCreateRequest,
) -> Auditoria:
    responsavel_id = dados.realizado_por_id or ator.id
    exigir_alcance_sobre_auditoria(
        usuario_id=ator.id,
        usuario_role=ator.role,
        equipe_ids=equipe_do_ator(session, ator),
        realizado_por_id=responsavel_id,
    )

    categoria = buscar_categoria_por_id(session, dados.categoria_id)
    if categoria is None:
        raise RecursoNaoEncontradoError("Categoria informada não encontrada.")
    if not categoria.ativa:
        raise RegraDeNegocioError("A categoria selecionada encontra-se inativa.")

    filial = buscar_filial_por_id(session, dados.filial_id)
    if filial is None:
        raise RecursoNaoEncontradoError("Filial informada não encontrada.")
    if not filial.ativa:
        raise RegraDeNegocioError("A filial selecionada encontra-se inativa.")

    responsavel = buscar_usuario_por_id(session, responsavel_id)
    if responsavel is None:
        raise RecursoNaoEncontradoError("Auditor responsável não encontrado.")
    if not responsavel.ativo:
        raise RegraDeNegocioError("O auditor responsável encontra-se inativo.")

    instante = utc_now()
    sequencial = reservar_proximo_numero(session, instante.year)
    atividades = [
        _montar_atividade_a_partir_do_pop(pop)
        for pop in listar_pops_publicados_com_passos(session, categoria.id)
    ]

    auditoria = Auditoria(
        codigo_relatorio=FORMATO_CODIGO_RELATORIO.format(ano=instante.year, sequencial=sequencial),
        ano_exercicio=instante.year,
        numero_sequencial=sequencial,
        data_inicio=dados.data_inicio,
        status=StatusAuditoria.EM_ELABORACAO,
        categoria_id=categoria.id,
        filial_id=filial.id,
        realizado_por_id=responsavel.id,
        criado_em=instante,
        atualizado_em=instante,
        atividades=atividades,
    )
    session.add(auditoria)
    session.flush()

    registrar_trilha_auditoria(
        session,
        entidade="Auditoria",
        entidade_id=auditoria.id,
        acao="CRIAR_AUDITORIA",
        ator_id=ator.id,
        detalhes={
            "codigo_relatorio": auditoria.codigo_relatorio,
            "total_atividades": len(atividades),
        },
    )
    session.commit()
    return recarregar_auditoria_completa(session, auditoria.id)


def atualizar_auditoria(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    dados: AuditoriaUpdateRequest,
) -> Auditoria:
    auditoria, _ = carregar_auditoria_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    exigir_auditoria_em_elaboracao(auditoria.status)

    campos = dados.model_fields_set
    novo_inicio = dados.data_inicio if "data_inicio" in campos else auditoria.data_inicio
    novo_fim = dados.data_final if "data_final" in campos else auditoria.data_final
    if novo_inicio is None:
        raise RegraDeNegocioError("A data de início é obrigatória.")
    if novo_fim is not None and novo_fim < novo_inicio:
        raise RegraDeNegocioError("A data final não pode ser anterior à data de início.")

    auditoria.data_inicio = novo_inicio
    auditoria.data_final = novo_fim
    auditoria.atualizado_em = utc_now()
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="Auditoria",
        entidade_id=auditoria.id,
        acao="ATUALIZAR_AUDITORIA",
        ator_id=ator.id,
        detalhes={"campos_alterados": sorted(campos)},
    )
    session.commit()
    return recarregar_auditoria_completa(session, auditoria.id)
