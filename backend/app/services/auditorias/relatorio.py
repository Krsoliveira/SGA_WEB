from sqlalchemy.orm import Session

from app.core.errors import RecursoNaoEncontradoError, RegraDeNegocioError
from app.domain.enums import StatusAuditoria
from app.domain.policies import exigir_alcance_sobre_auditoria, exigir_auditoria_em_elaboracao
from app.models.base import utc_now
from app.models.entities import Auditoria, AuditoriaColaborador, Usuario
from app.repositories.auditorias_repo import reservar_proximo_numero
from app.repositories.cadastros_repo import buscar_categoria_por_id, buscar_filial_por_id
from app.repositories.filial_catalogo_repo import (
    adicionar_vinculos_filial_catalogo,
    listar_catalogo_ativo_por_ids,
    listar_catalogo_ids_da_filial,
)
from app.repositories.trilha_repo import registrar_trilha_auditoria
from app.repositories.usuarios_repo import (
    buscar_usuario_por_id,
    listar_usuarios_ativos_por_ids,
)
from app.schemas.auditorias import AuditoriaCreateRequest, AuditoriaUpdateRequest
from app.services.auditorias.abertura_catalogo import montar_atividades_de_catalogo_ids
from app.services.auditorias.alcance import (
    carregar_auditoria_no_alcance,
    equipe_do_ator,
    recarregar_auditoria_completa,
)

FORMATO_CODIGO_RELATORIO = "{ano}.{sequencial:04d}"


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

    extras = list(dict.fromkeys(dados.catalogo_somente_auditoria_ids))
    perpetuar = list(dict.fromkeys(dados.catalogo_perpetuar_unidade_ids))
    if extras or perpetuar:
        todos = list(dict.fromkeys(extras + perpetuar))
        encontrados = listar_catalogo_ativo_por_ids(
            session,
            catalogo_ids=todos,
            tipo_negocio_id=filial.tipo_negocio_id,
        )
        if len(encontrados) != len(todos):
            raise RegraDeNegocioError(
                "Atividades extras devem estar ativas e pertencer ao tipo de negócio da unidade."
            )
    if perpetuar:
        adicionar_vinculos_filial_catalogo(session, filial_id=filial.id, catalogo_ids=perpetuar)

    pacote_ids = list(
        dict.fromkeys(listar_catalogo_ids_da_filial(session, filial.id) + extras + perpetuar)
    )
    if not pacote_ids:
        raise RegraDeNegocioError(
            "A unidade não possui atividades padrão vinculadas. Cadastre o pacote na filial."
        )

    instante = utc_now()
    sequencial = reservar_proximo_numero(session, instante.year)
    atividades = montar_atividades_de_catalogo_ids(
        session,
        catalogo_ids=pacote_ids,
        tipo_negocio_id=filial.tipo_negocio_id,
    )

    auditoria = Auditoria(
        codigo_relatorio=FORMATO_CODIGO_RELATORIO.format(ano=instante.year, sequencial=sequencial),
        ano_exercicio=instante.year,
        numero_sequencial=sequencial,
        data_inicio=dados.data_inicio,
        data_final=dados.data_prevista_termino,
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


def _sincronizar_equipe_participante(
    auditoria: Auditoria,
    novos_ids: list[int],
) -> None:
    desejados = set(novos_ids)
    atuais = {vinculo.usuario_id for vinculo in auditoria.vinculos_equipe}
    auditoria.vinculos_equipe[:] = [
        vinculo for vinculo in auditoria.vinculos_equipe if vinculo.usuario_id in desejados
    ]
    for usuario_id in sorted(desejados - atuais):
        auditoria.vinculos_equipe.append(
            AuditoriaColaborador(auditoria_id=auditoria.id, usuario_id=usuario_id)
        )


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

    equipe_ids = dados.equipe_participante_ids if "equipe_participante_ids" in campos else None
    if equipe_ids is not None:
        encontrados = listar_usuarios_ativos_por_ids(session, equipe_ids)
        if len(encontrados) != len(equipe_ids):
            raise RegraDeNegocioError(
                "Todos os colaboradores informados na equipe devem existir e estar ativos."
            )

    auditoria.data_inicio = novo_inicio
    auditoria.data_final = novo_fim
    if "texto_introdutorio" in campos:
        auditoria.texto_introdutorio = dados.texto_introdutorio
    if "sugestoes_orientacoes" in campos:
        auditoria.sugestoes_orientacoes = dados.sugestoes_orientacoes
    if equipe_ids is not None:
        _sincronizar_equipe_participante(auditoria, equipe_ids)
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
