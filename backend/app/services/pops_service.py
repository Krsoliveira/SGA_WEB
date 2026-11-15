from sqlalchemy.orm import Session

from app.core.errors import RecursoNaoEncontradoError, RegraDeNegocioError
from app.domain.enums import Role, StatusPOP
from app.domain.pop_policies import (
    exigir_alcance_autoria_ou_gestao_pop,
    exigir_alcance_leitura_pop,
    exigir_pop_em_rascunho,
    validar_arquivamento_pop,
    validar_devolucao_pop,
    validar_exclusao_fisica_pop,
    validar_publicacao_pop,
    validar_submissao_pop,
)
from app.models.base import utc_now
from app.models.entities import POP, Categoria, PassoPOP, Usuario
from app.repositories.cadastros_repo import buscar_categoria_por_id
from app.repositories.pops_repo import (
    buscar_pop_com_passos,
    listar_pops_paginados,
    pop_possui_auditorias_vinculadas,
)
from app.repositories.query_utils import DEFAULT_PAGE_SIZE, PaginaResultado
from app.repositories.trilha_repo import registrar_trilha_auditoria
from app.schemas.pops import (
    PassoPOPInput,
    POPCreateRequest,
    POPSubstituirPassosRequest,
    POPUpdateRequest,
)


def _carregar_categoria_ativa(session: Session, categoria_id: int) -> Categoria:
    categoria = buscar_categoria_por_id(session, categoria_id)
    if categoria is None:
        raise RecursoNaoEncontradoError("Categoria informada não encontrada.")
    if not categoria.ativa:
        raise RegraDeNegocioError("A categoria selecionada encontra-se inativa.")
    return categoria


def _carregar_pop_obrigatorio(session: Session, pop_id: int) -> POP:
    pop = buscar_pop_com_passos(session, pop_id)
    if pop is None:
        raise RecursoNaoEncontradoError("POP não encontrado.")
    return pop


def _montar_entidades_passos(passos_input: list[PassoPOPInput]) -> list[PassoPOP]:
    return [
        PassoPOP(
            tipo=item.tipo,
            conteudo=item.conteudo,
            ordem=indice,
        )
        for indice, item in enumerate(passos_input, start=1)
    ]


def listar_pops(
    session: Session,
    *,
    ator: Usuario,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
    busca: str | None = None,
    categoria_id: int | None = None,
    status: StatusPOP | None = None,
) -> PaginaResultado[POP]:
    auditor_restrito = ator.id if ator.role == Role.AUDITOR else None
    return listar_pops_paginados(
        session,
        page=page,
        size=size,
        busca=busca,
        categoria_id=categoria_id,
        status=status,
        auditor_id_restrito=auditor_restrito,
    )


def obter_pop_detalhe(
    session: Session,
    *,
    ator: Usuario,
    pop_id: int,
) -> POP:
    pop = _carregar_pop_obrigatorio(session, pop_id)
    exigir_alcance_leitura_pop(
        usuario_id=ator.id,
        usuario_role=ator.role,
        autor_id=pop.autor_id,
        status_atual=pop.status,
    )
    return pop


def criar_pop(
    session: Session,
    *,
    ator: Usuario,
    dados: POPCreateRequest,
) -> POP:
    _carregar_categoria_ativa(session, dados.categoria_id)

    pop = POP(
        titulo=dados.titulo,
        status=StatusPOP.RASCUNHO,
        categoria_id=dados.categoria_id,
        autor_id=ator.id,
        passos=_montar_entidades_passos(dados.passos),
    )
    session.add(pop)
    session.flush()

    registrar_trilha_auditoria(
        session,
        entidade="POP",
        entidade_id=pop.id,
        acao="CRIAR_POP_RASCUNHO",
        ator_id=ator.id,
        detalhes={
            "titulo": pop.titulo,
            "categoria_id": pop.categoria_id,
            "total_passos": len(pop.passos),
        },
    )
    session.commit()
    return _carregar_pop_obrigatorio(session, pop.id)


def atualizar_metadados_pop(
    session: Session,
    *,
    ator: Usuario,
    pop_id: int,
    dados: POPUpdateRequest,
) -> POP:
    pop = _carregar_pop_obrigatorio(session, pop_id)
    exigir_alcance_autoria_ou_gestao_pop(
        usuario_id=ator.id,
        usuario_role=ator.role,
        autor_id=pop.autor_id,
    )
    exigir_pop_em_rascunho(pop.status)

    campos_enviados = dados.model_fields_set
    if "categoria_id" in campos_enviados and dados.categoria_id is not None:
        _carregar_categoria_ativa(session, dados.categoria_id)

    if "titulo" in campos_enviados and dados.titulo is not None:
        pop.titulo = dados.titulo
    if "categoria_id" in campos_enviados and dados.categoria_id is not None:
        pop.categoria_id = dados.categoria_id
    pop.atualizado_em = utc_now()

    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="POP",
        entidade_id=pop.id,
        acao="ATUALIZAR_POP_RASCUNHO",
        ator_id=ator.id,
        detalhes={"campos_alterados": sorted(campos_enviados)},
    )
    session.commit()
    return _carregar_pop_obrigatorio(session, pop.id)


def substituir_passos_pop(
    session: Session,
    *,
    ator: Usuario,
    pop_id: int,
    dados: POPSubstituirPassosRequest,
) -> POP:
    pop = _carregar_pop_obrigatorio(session, pop_id)
    exigir_alcance_autoria_ou_gestao_pop(
        usuario_id=ator.id,
        usuario_role=ator.role,
        autor_id=pop.autor_id,
    )
    exigir_pop_em_rascunho(pop.status)

    pop.passos.clear()
    session.flush()
    pop.passos.extend(_montar_entidades_passos(dados.passos))
    pop.atualizado_em = utc_now()

    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="POP",
        entidade_id=pop.id,
        acao="ATUALIZAR_PASSOS_POP",
        ator_id=ator.id,
        detalhes={"total_passos": len(dados.passos)},
    )
    session.commit()
    return _carregar_pop_obrigatorio(session, pop.id)


def submeter_pop_para_revisao(
    session: Session,
    *,
    ator: Usuario,
    pop_id: int,
) -> POP:
    pop = _carregar_pop_obrigatorio(session, pop_id)
    validar_submissao_pop(
        usuario_id=ator.id,
        usuario_role=ator.role,
        autor_id=pop.autor_id,
        status_atual=pop.status,
        total_passos=len(pop.passos),
    )

    pop.status = StatusPOP.PENDENTE_REVISAO
    pop.atualizado_em = utc_now()
    session.flush()

    registrar_trilha_auditoria(
        session,
        entidade="POP",
        entidade_id=pop.id,
        acao="SUBMETER_POP_REVISAO",
        ator_id=ator.id,
    )
    session.commit()
    return _carregar_pop_obrigatorio(session, pop.id)


def publicar_pop(
    session: Session,
    *,
    ator: Usuario,
    pop_id: int,
) -> POP:
    pop = _carregar_pop_obrigatorio(session, pop_id)
    validar_publicacao_pop(
        revisor_role=ator.role,
        status_atual=pop.status,
        total_passos=len(pop.passos),
        categoria_ativa=pop.categoria.ativa,
    )

    status_anterior = pop.status
    pop.status = StatusPOP.PUBLICADO
    pop.atualizado_em = utc_now()
    session.flush()

    registrar_trilha_auditoria(
        session,
        entidade="POP",
        entidade_id=pop.id,
        acao="PUBLICAR_POP",
        ator_id=ator.id,
        detalhes={"de": str(status_anterior), "para": str(StatusPOP.PUBLICADO)},
    )
    session.commit()
    return _carregar_pop_obrigatorio(session, pop.id)


def devolver_pop_para_rascunho(
    session: Session,
    *,
    ator: Usuario,
    pop_id: int,
) -> POP:
    pop = _carregar_pop_obrigatorio(session, pop_id)
    validar_devolucao_pop(
        revisor_role=ator.role,
        status_atual=pop.status,
    )

    pop.status = StatusPOP.RASCUNHO
    pop.atualizado_em = utc_now()
    session.flush()

    registrar_trilha_auditoria(
        session,
        entidade="POP",
        entidade_id=pop.id,
        acao="DEVOLVER_POP_RASCUNHO",
        ator_id=ator.id,
    )
    session.commit()
    return _carregar_pop_obrigatorio(session, pop.id)


def arquivar_pop(
    session: Session,
    *,
    ator: Usuario,
    pop_id: int,
) -> POP:
    pop = _carregar_pop_obrigatorio(session, pop_id)
    validar_arquivamento_pop(
        revisor_role=ator.role,
        status_atual=pop.status,
    )

    pop.status = StatusPOP.ARQUIVADO
    pop.atualizado_em = utc_now()
    session.flush()

    registrar_trilha_auditoria(
        session,
        entidade="POP",
        entidade_id=pop.id,
        acao="ARQUIVAR_POP",
        ator_id=ator.id,
    )
    session.commit()
    return _carregar_pop_obrigatorio(session, pop.id)


def excluir_pop_rascunho(
    session: Session,
    *,
    ator: Usuario,
    pop_id: int,
) -> None:
    pop = _carregar_pop_obrigatorio(session, pop_id)
    referenciado = pop_possui_auditorias_vinculadas(session, pop.id)
    validar_exclusao_fisica_pop(
        usuario_id=ator.id,
        usuario_role=ator.role,
        autor_id=pop.autor_id,
        status_atual=pop.status,
        referenciado_em_auditorias=referenciado,
    )

    titulo_removido = pop.titulo
    pop_id_removido = pop.id
    session.delete(pop)
    session.flush()

    registrar_trilha_auditoria(
        session,
        entidade="POP",
        entidade_id=pop_id_removido,
        acao="EXCLUIR_POP_RASCUNHO",
        ator_id=ator.id,
        detalhes={"titulo": titulo_removido},
    )
    session.commit()
