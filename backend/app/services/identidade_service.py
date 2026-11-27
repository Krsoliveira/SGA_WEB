from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.errors import AcessoNegadoError, ConflitoDeEstadoError, RecursoNaoEncontradoError
from app.core.uuid_catalogo import gerar_uuid_catalogo
from app.domain.enums import Role
from app.models.entities import (
    CatalogoAtividadePadrao,
    CatalogoAtividadePesoHistorico,
    TipoNegocio,
    Usuario,
)
from app.repositories.identidade_repo import (
    buscar_catalogo_por_id,
    buscar_tipo_negocio_por_id,
    existe_tipo_negocio_com_codigo,
    existe_tipo_negocio_com_nome,
    listar_catalogo_paginado,
    listar_historico_peso_paginado,
    listar_tipos_negocio_paginados,
)
from app.repositories.query_utils import DEFAULT_PAGE_SIZE, PaginaResultado
from app.repositories.trilha_repo import registrar_trilha_auditoria
from app.schemas.identidade import (
    CatalogoAtividadePadraoCreateRequest,
    CatalogoAtividadePadraoUpdateRequest,
    TipoNegocioCreateRequest,
    TipoNegocioUpdateRequest,
)


def _exigir_gestor_organizacional(ator: Usuario) -> None:
    if ator.role not in (Role.ADMIN, Role.MANAGER):
        msg = "Apenas gerentes e administradores podem gerenciar tipos de negócio e catálogo."
        raise AcessoNegadoError(msg)


def listar_tipos_negocio(
    session: Session,
    *,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
    busca: str | None = None,
    ativa: bool | None = None,
) -> PaginaResultado[TipoNegocio]:
    return listar_tipos_negocio_paginados(
        session,
        page=page,
        size=size,
        busca=busca,
        ativa=ativa,
    )


def criar_tipo_negocio(
    session: Session,
    *,
    ator: Usuario,
    dados: TipoNegocioCreateRequest,
) -> TipoNegocio:
    _exigir_gestor_organizacional(ator)

    if existe_tipo_negocio_com_codigo(session, dados.codigo):
        raise ConflitoDeEstadoError("Já existe um tipo de negócio com este código.")
    if existe_tipo_negocio_com_nome(session, dados.nome):
        raise ConflitoDeEstadoError("Já existe um tipo de negócio com este nome.")

    tipo = TipoNegocio(codigo=dados.codigo, nome=dados.nome, ativa=dados.ativa)
    session.add(tipo)
    session.flush()

    registrar_trilha_auditoria(
        session,
        entidade="TipoNegocio",
        entidade_id=tipo.id,
        acao="CRIAR_TIPO_NEGOCIO",
        ator_id=ator.id,
        detalhes={"codigo": tipo.codigo, "nome": tipo.nome, "ativa": tipo.ativa},
    )
    session.commit()
    session.refresh(tipo)
    return tipo


def atualizar_tipo_negocio(
    session: Session,
    *,
    ator: Usuario,
    tipo_id: int,
    dados: TipoNegocioUpdateRequest,
) -> TipoNegocio:
    _exigir_gestor_organizacional(ator)

    tipo = buscar_tipo_negocio_por_id(session, tipo_id)
    if tipo is None:
        raise RecursoNaoEncontradoError("Tipo de negócio não encontrado.")

    campos_enviados = dados.model_fields_set
    if (
        "nome" in campos_enviados
        and dados.nome is not None
        and existe_tipo_negocio_com_nome(session, dados.nome, ignorar_id=tipo.id)
    ):
        raise ConflitoDeEstadoError("Já existe outro tipo de negócio com este nome.")

    if "nome" in campos_enviados and dados.nome is not None:
        tipo.nome = dados.nome
    if "ativa" in campos_enviados and dados.ativa is not None:
        tipo.ativa = dados.ativa

    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="TipoNegocio",
        entidade_id=tipo.id,
        acao="ATUALIZAR_TIPO_NEGOCIO",
        ator_id=ator.id,
        detalhes={"campos_alterados": sorted(campos_enviados)},
    )
    session.commit()
    session.refresh(tipo)
    return tipo


def listar_catalogo_atividades(
    session: Session,
    *,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
    busca: str | None = None,
    tipo_negocio_id: int | None = None,
    ativa: bool | None = None,
) -> PaginaResultado[CatalogoAtividadePadrao]:
    return listar_catalogo_paginado(
        session,
        page=page,
        size=size,
        busca=busca,
        tipo_negocio_id=tipo_negocio_id,
        ativa=ativa,
    )


def obter_catalogo_atividade(
    session: Session,
    *,
    catalogo_id: int,
) -> CatalogoAtividadePadrao:
    item = buscar_catalogo_por_id(session, catalogo_id)
    if item is None:
        raise RecursoNaoEncontradoError("Item do catálogo não encontrado.")
    return item


def criar_catalogo_atividade(
    session: Session,
    *,
    ator: Usuario,
    dados: CatalogoAtividadePadraoCreateRequest,
) -> CatalogoAtividadePadrao:
    _exigir_gestor_organizacional(ator)

    tipo = buscar_tipo_negocio_por_id(session, dados.tipo_negocio_id)
    if tipo is None:
        raise RecursoNaoEncontradoError("Tipo de negócio informado não encontrado.")
    if not tipo.ativa:
        raise ConflitoDeEstadoError("O tipo de negócio informado está inativo.")

    item = CatalogoAtividadePadrao(
        uuid=gerar_uuid_catalogo(),
        tipo_negocio_id=dados.tipo_negocio_id,
        titulo=dados.titulo,
        descricao=dados.descricao,
        peso=dados.peso,
        ativa=dados.ativa,
    )
    session.add(item)
    session.flush()

    registrar_trilha_auditoria(
        session,
        entidade="CatalogoAtividadePadrao",
        entidade_id=item.id,
        acao="CRIAR_CATALOGO_ATIVIDADE",
        ator_id=ator.id,
        detalhes={"uuid": str(item.uuid), "titulo": item.titulo, "peso": str(item.peso)},
    )
    session.commit()
    session.refresh(item)
    return item


def atualizar_catalogo_atividade(
    session: Session,
    *,
    ator: Usuario,
    catalogo_id: int,
    dados: CatalogoAtividadePadraoUpdateRequest,
) -> CatalogoAtividadePadrao:
    _exigir_gestor_organizacional(ator)

    item = buscar_catalogo_por_id(session, catalogo_id)
    if item is None:
        raise RecursoNaoEncontradoError("Item do catálogo não encontrado.")

    campos_enviados = dados.model_fields_set
    if "titulo" in campos_enviados and dados.titulo is not None:
        item.titulo = dados.titulo
    if "descricao" in campos_enviados:
        item.descricao = dados.descricao
    if "ativa" in campos_enviados and dados.ativa is not None:
        item.ativa = dados.ativa
    if "peso" in campos_enviados and dados.peso is not None:
        peso_novo: Decimal = dados.peso
        if peso_novo != item.peso:
            historico = CatalogoAtividadePesoHistorico(
                catalogo_atividade_id=item.id,
                peso_anterior=item.peso,
                peso_novo=peso_novo,
                alterado_por_id=ator.id,
            )
            session.add(historico)
            item.peso = peso_novo

    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="CatalogoAtividadePadrao",
        entidade_id=item.id,
        acao="ATUALIZAR_CATALOGO_ATIVIDADE",
        ator_id=ator.id,
        detalhes={"uuid": str(item.uuid), "campos_alterados": sorted(campos_enviados)},
    )
    session.commit()
    session.refresh(item)
    return item


def desativar_catalogo_atividade(
    session: Session,
    *,
    ator: Usuario,
    catalogo_id: int,
) -> CatalogoAtividadePadrao:
    _exigir_gestor_organizacional(ator)

    item = buscar_catalogo_por_id(session, catalogo_id)
    if item is None:
        raise RecursoNaoEncontradoError("Item do catálogo não encontrado.")

    item.ativa = False
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="CatalogoAtividadePadrao",
        entidade_id=item.id,
        acao="DESATIVAR_CATALOGO_ATIVIDADE",
        ator_id=ator.id,
        detalhes={"uuid": str(item.uuid), "titulo": item.titulo, "ativa": False},
    )
    session.commit()
    session.refresh(item)
    return item


def listar_historico_peso_catalogo(
    session: Session,
    *,
    catalogo_id: int,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
) -> PaginaResultado[CatalogoAtividadePesoHistorico]:
    item = buscar_catalogo_por_id(session, catalogo_id)
    if item is None:
        raise RecursoNaoEncontradoError("Item do catálogo não encontrado.")
    return listar_historico_peso_paginado(session, catalogo_id=catalogo_id, page=page, size=size)
