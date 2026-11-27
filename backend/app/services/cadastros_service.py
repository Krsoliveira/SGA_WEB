from sqlalchemy.orm import Session

from app.core.errors import (
    AcessoNegadoError,
    ConflitoDeEstadoError,
    RecursoNaoEncontradoError,
    RegraDeNegocioError,
)
from app.domain.enums import Role
from app.models.entities import Categoria, Filial, Usuario
from app.repositories.cadastros_repo import (
    buscar_categoria_por_id,
    buscar_filial_por_id,
    existe_categoria_com_nome,
    existe_filial_com_nome,
    listar_categorias_paginadas,
    listar_filiais_paginadas,
    proximo_codigo_categoria,
    proximo_codigo_filial,
)
from app.repositories.filial_catalogo_repo import (
    listar_catalogo_ativo_por_ids,
    substituir_vinculos_filial_catalogo,
)
from app.repositories.identidade_repo import buscar_tipo_negocio_por_id
from app.repositories.query_utils import DEFAULT_PAGE_SIZE, PaginaResultado
from app.repositories.trilha_repo import registrar_trilha_auditoria
from app.schemas.cadastros import (
    CategoriaCreateRequest,
    CategoriaUpdateRequest,
    FilialCreateRequest,
    FilialUpdateRequest,
)


def _validar_catalogo_padrao_ids(
    session: Session,
    *,
    tipo_negocio_id: int,
    catalogo_ids: list[int],
) -> None:
    unicos = list(dict.fromkeys(catalogo_ids))
    if len(unicos) != len(catalogo_ids):
        raise RegraDeNegocioError("Lista de atividades padrão contém IDs duplicados.")
    encontrados = listar_catalogo_ativo_por_ids(
        session,
        catalogo_ids=unicos,
        tipo_negocio_id=tipo_negocio_id,
    )
    if len(encontrados) != len(unicos):
        raise RegraDeNegocioError(
            "Todas as atividades padrão devem estar ativas e pertencer "
            "ao tipo de negócio da unidade."
        )


def _exigir_gestor_organizacional(ator: Usuario) -> None:
    if ator.role not in (Role.ADMIN, Role.MANAGER):
        msg = "Apenas gerentes e administradores podem gerenciar filiais e categorias."
        raise AcessoNegadoError(msg)


def listar_filiais(
    session: Session,
    *,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
    busca: str | None = None,
    ativa: bool | None = None,
) -> PaginaResultado[Filial]:
    return listar_filiais_paginadas(
        session,
        page=page,
        size=size,
        busca=busca,
        ativa=ativa,
    )


def obter_filial(
    session: Session,
    *,
    filial_id: int,
) -> Filial:
    filial = buscar_filial_por_id(session, filial_id)
    if filial is None:
        raise RecursoNaoEncontradoError("Filial não encontrada.")
    return filial


def criar_filial(
    session: Session,
    *,
    ator: Usuario,
    dados: FilialCreateRequest,
) -> Filial:
    _exigir_gestor_organizacional(ator)

    if existe_filial_com_nome(session, dados.nome):
        raise ConflitoDeEstadoError("Já existe uma filial cadastrada com este nome.")

    tipo_negocio = buscar_tipo_negocio_por_id(session, dados.tipo_negocio_id)
    if tipo_negocio is None:
        raise RecursoNaoEncontradoError("Tipo de negócio informado não encontrado.")
    if not tipo_negocio.ativa:
        raise ConflitoDeEstadoError("O tipo de negócio informado está inativo.")

    _validar_catalogo_padrao_ids(
        session,
        tipo_negocio_id=tipo_negocio.id,
        catalogo_ids=dados.catalogo_padrao_ids,
    )

    filial = Filial(
        codigo=proximo_codigo_filial(session),
        nome=dados.nome,
        cidade=dados.cidade,
        tipo_negocio_id=tipo_negocio.id,
        ativa=dados.ativa,
    )
    session.add(filial)
    session.flush()
    substituir_vinculos_filial_catalogo(
        session,
        filial_id=filial.id,
        catalogo_ids=list(dict.fromkeys(dados.catalogo_padrao_ids)),
    )

    registrar_trilha_auditoria(
        session,
        entidade="Filial",
        entidade_id=filial.id,
        acao="CRIAR_FILIAL",
        ator_id=ator.id,
        detalhes={
            "codigo": filial.codigo,
            "nome": filial.nome,
            "cidade": filial.cidade,
            "ativa": filial.ativa,
            "catalogo_padrao_ids": dados.catalogo_padrao_ids,
        },
    )
    session.commit()
    session.refresh(filial)
    return filial


def atualizar_filial(
    session: Session,
    *,
    ator: Usuario,
    filial_id: int,
    dados: FilialUpdateRequest,
) -> Filial:
    _exigir_gestor_organizacional(ator)

    filial = buscar_filial_por_id(session, filial_id)
    if filial is None:
        raise RecursoNaoEncontradoError("Filial não encontrada.")

    campos_enviados = dados.model_fields_set
    if (
        "nome" in campos_enviados
        and dados.nome is not None
        and existe_filial_com_nome(session, dados.nome, ignorar_id=filial.id)
    ):
        raise ConflitoDeEstadoError("Já existe outra filial cadastrada com este nome.")

    tipo_negocio_alvo_id = filial.tipo_negocio_id
    if "tipo_negocio_id" in campos_enviados and dados.tipo_negocio_id is not None:
        tipo_negocio = buscar_tipo_negocio_por_id(session, dados.tipo_negocio_id)
        if tipo_negocio is None:
            raise RecursoNaoEncontradoError("Tipo de negócio informado não encontrado.")
        if not tipo_negocio.ativa:
            raise ConflitoDeEstadoError("O tipo de negócio informado está inativo.")
        tipo_negocio_alvo_id = tipo_negocio.id

    novos_catalogo_ids: list[int] | None = None
    if "catalogo_padrao_ids" in campos_enviados and dados.catalogo_padrao_ids is not None:
        _validar_catalogo_padrao_ids(
            session,
            tipo_negocio_id=tipo_negocio_alvo_id,
            catalogo_ids=dados.catalogo_padrao_ids,
        )
        novos_catalogo_ids = list(dict.fromkeys(dados.catalogo_padrao_ids))
    elif tipo_negocio_alvo_id != filial.tipo_negocio_id:
        _validar_catalogo_padrao_ids(
            session,
            tipo_negocio_id=tipo_negocio_alvo_id,
            catalogo_ids=filial.catalogo_padrao_ids,
        )

    if "nome" in campos_enviados and dados.nome is not None:
        filial.nome = dados.nome
    if "cidade" in campos_enviados and dados.cidade is not None:
        filial.cidade = dados.cidade
    if "ativa" in campos_enviados and dados.ativa is not None:
        filial.ativa = dados.ativa
    if "tipo_negocio_id" in campos_enviados and dados.tipo_negocio_id is not None:
        filial.tipo_negocio_id = tipo_negocio_alvo_id
    if novos_catalogo_ids is not None:
        substituir_vinculos_filial_catalogo(
            session,
            filial_id=filial.id,
            catalogo_ids=novos_catalogo_ids,
        )

    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="Filial",
        entidade_id=filial.id,
        acao="ATUALIZAR_FILIAL",
        ator_id=ator.id,
        detalhes={"campos_alterados": sorted(campos_enviados)},
    )
    session.commit()
    session.expire(filial, ["vinculos_catalogo"])
    session.refresh(filial)
    return filial


def desativar_filial(
    session: Session,
    *,
    ator: Usuario,
    filial_id: int,
) -> Filial:
    _exigir_gestor_organizacional(ator)

    filial = buscar_filial_por_id(session, filial_id)
    if filial is None:
        raise RecursoNaoEncontradoError("Filial não encontrada.")

    filial.ativa = False
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="Filial",
        entidade_id=filial.id,
        acao="DESATIVAR_FILIAL",
        ator_id=ator.id,
        detalhes={"codigo": filial.codigo, "nome": filial.nome, "ativa": False},
    )
    session.commit()
    session.refresh(filial)
    return filial


def listar_categorias(
    session: Session,
    *,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
    busca: str | None = None,
    ativa: bool | None = None,
) -> PaginaResultado[Categoria]:
    return listar_categorias_paginadas(
        session,
        page=page,
        size=size,
        busca=busca,
        ativa=ativa,
    )


def criar_categoria(
    session: Session,
    *,
    ator: Usuario,
    dados: CategoriaCreateRequest,
) -> Categoria:
    _exigir_gestor_organizacional(ator)

    if existe_categoria_com_nome(session, dados.nome):
        raise ConflitoDeEstadoError("Já existe uma categoria cadastrada com este nome.")

    categoria = Categoria(
        codigo=proximo_codigo_categoria(session),
        nome=dados.nome,
        ativa=dados.ativa,
    )
    session.add(categoria)
    session.flush()

    registrar_trilha_auditoria(
        session,
        entidade="Categoria",
        entidade_id=categoria.id,
        acao="CRIAR_CATEGORIA",
        ator_id=ator.id,
        detalhes={"nome": categoria.nome, "ativa": categoria.ativa},
    )
    session.commit()
    session.refresh(categoria)
    return categoria


def atualizar_categoria(
    session: Session,
    *,
    ator: Usuario,
    categoria_id: int,
    dados: CategoriaUpdateRequest,
) -> Categoria:
    _exigir_gestor_organizacional(ator)

    categoria = buscar_categoria_por_id(session, categoria_id)
    if categoria is None:
        raise RecursoNaoEncontradoError("Categoria não encontrada.")

    campos_enviados = dados.model_fields_set
    if (
        "nome" in campos_enviados
        and dados.nome is not None
        and existe_categoria_com_nome(session, dados.nome, ignorar_id=categoria.id)
    ):
        raise ConflitoDeEstadoError("Já existe outra categoria cadastrada com este nome.")

    if "nome" in campos_enviados and dados.nome is not None:
        categoria.nome = dados.nome
    if "ativa" in campos_enviados and dados.ativa is not None:
        categoria.ativa = dados.ativa

    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="Categoria",
        entidade_id=categoria.id,
        acao="ATUALIZAR_CATEGORIA",
        ator_id=ator.id,
        detalhes={"campos_alterados": sorted(campos_enviados)},
    )
    session.commit()
    session.refresh(categoria)
    return categoria
