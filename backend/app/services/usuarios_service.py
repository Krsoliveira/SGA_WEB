from sqlalchemy.orm import Session

from app.core.errors import (
    AcessoNegadoError,
    ConflitoDeEstadoError,
    RecursoNaoEncontradoError,
    RegraDeNegocioError,
)
from app.core.security import gerar_hash_senha
from app.domain.enums import Role
from app.models.entities import Usuario
from app.repositories.query_utils import DEFAULT_PAGE_SIZE, PaginaResultado
from app.repositories.trilha_repo import registrar_trilha_auditoria
from app.repositories.usuarios_repo import (
    buscar_usuario_por_id,
    contar_admins_ativos,
    existe_usuario_com_codigo,
    existe_usuario_com_username,
    listar_ids_equipe_do_gerente,
    listar_usuarios_paginados,
)
from app.schemas.usuarios import UsuarioAdminUpdateRequest, UsuarioCreateRequest


def _exigir_admin(ator: Usuario) -> None:
    if ator.role != Role.ADMIN:
        raise AcessoNegadoError("Operação restrita a administradores do sistema.")


def _validar_gerente_designado(
    session: Session,
    gerente_id: int | None,
    *,
    usuario_alvo_id: int | None = None,
) -> None:
    if gerente_id is None:
        return
    if usuario_alvo_id is not None and gerente_id == usuario_alvo_id:
        raise RegraDeNegocioError("Um usuário não pode ser designado como próprio gerente.")

    gerente = buscar_usuario_por_id(session, gerente_id)
    if gerente is None or not gerente.ativo or gerente.role not in (Role.MANAGER, Role.ADMIN):
        msg = "O gerente informado deve existir, estar ativo e possuir perfil MANAGER ou ADMIN."
        raise RegraDeNegocioError(msg)


def listar_usuarios(
    session: Session,
    *,
    ator: Usuario,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
    busca: str | None = None,
    role: Role | None = None,
    ativo: bool | None = None,
) -> PaginaResultado[Usuario]:
    """Lista usuários paginados respeitando o alcance hierárquico do solicitante."""
    if ator.role == Role.AUDITOR:
        raise AcessoNegadoError("Apenas administradores e gerentes podem listar usuários.")

    restrito_ao_gerente_id = ator.id if ator.role == Role.MANAGER else None
    return listar_usuarios_paginados(
        session,
        page=page,
        size=size,
        busca=busca,
        role=role,
        ativo=ativo,
        restrito_ao_gerente_id=restrito_ao_gerente_id,
    )


def obter_usuario_detalhe(
    session: Session,
    *,
    ator: Usuario,
    usuario_id: int,
) -> Usuario:
    """Retorna usuário específico verificando alcance por objeto antes de expor existência."""
    if ator.role == Role.AUDITOR and usuario_id != ator.id:
        raise AcessoNegadoError("Você não possui permissão para consultar dados de outro usuário.")

    if ator.role == Role.MANAGER and usuario_id != ator.id:
        equipe_ids = listar_ids_equipe_do_gerente(session, ator.id)
        if usuario_id not in equipe_ids:
            raise AcessoNegadoError("Você só possui alcance sobre integrantes da sua equipe.")

    alvo = buscar_usuario_por_id(session, usuario_id)
    if alvo is None:
        raise RecursoNaoEncontradoError("Usuário não encontrado.")
    return alvo


def criar_usuario(
    session: Session,
    *,
    ator: Usuario,
    dados: UsuarioCreateRequest,
) -> Usuario:
    """Cria nova conta funcional (exclusivo ADMIN) validando unicidade e hierarquia antes."""
    _exigir_admin(ator)

    if existe_usuario_com_codigo(session, dados.codigo):
        raise ConflitoDeEstadoError("Já existe um usuário cadastrado com este código funcional.")
    if existe_usuario_com_username(session, dados.username):
        raise ConflitoDeEstadoError("Já existe um usuário cadastrado com este username.")
    _validar_gerente_designado(session, dados.gerente_id)

    novo = Usuario(
        codigo=dados.codigo,
        nome_completo=dados.nome_completo,
        username=dados.username,
        senha_hash=gerar_hash_senha(dados.senha),
        role=dados.role,
        gerente_id=dados.gerente_id,
        ativo=dados.ativo,
        cargo_funcional=dados.cargo_funcional,
        data_admissao=dados.data_admissao,
    )
    session.add(novo)
    session.flush()

    registrar_trilha_auditoria(
        session,
        entidade="Usuario",
        entidade_id=novo.id,
        acao="CRIAR_USUARIO",
        ator_id=ator.id,
        detalhes={
            "codigo": novo.codigo,
            "username": novo.username,
            "role": str(novo.role),
            "ativo": novo.ativo,
            "gerente_id": novo.gerente_id,
        },
    )
    session.commit()
    session.refresh(novo)
    return novo


def atualizar_usuario_admin(
    session: Session,
    *,
    ator: Usuario,
    usuario_id: int,
    dados: UsuarioAdminUpdateRequest,
) -> Usuario:
    """Atualiza conta funcional validando todas as restrições de segurança antes de mutar."""
    _exigir_admin(ator)

    alvo = buscar_usuario_por_id(session, usuario_id)
    if alvo is None:
        raise RecursoNaoEncontradoError("Usuário não encontrado.")

    campos_enviados = dados.model_fields_set
    novo_role = dados.role if "role" in campos_enviados and dados.role is not None else alvo.role
    novo_ativo = (
        dados.ativo if "ativo" in campos_enviados and dados.ativo is not None else alvo.ativo
    )

    if ator.id == alvo.id:
        if not novo_ativo:
            raise RegraDeNegocioError("Não é permitido desativar a própria conta administrativa.")
        if novo_role != Role.ADMIN:
            raise RegraDeNegocioError("Não é permitido remover o próprio perfil de administrador.")

    perdera_admin_ativo = (
        alvo.role == Role.ADMIN and alvo.ativo and (novo_role != Role.ADMIN or not novo_ativo)
    )
    if perdera_admin_ativo and contar_admins_ativos(session, ignorar_id=alvo.id) == 0:
        raise RegraDeNegocioError("O sistema deve manter ao menos um administrador ativo.")

    if (
        "username" in campos_enviados
        and dados.username is not None
        and existe_usuario_com_username(session, dados.username, ignorar_id=alvo.id)
    ):
        raise ConflitoDeEstadoError("Já existe outro usuário cadastrado com este username.")

    if "gerente_id" in campos_enviados:
        _validar_gerente_designado(session, dados.gerente_id, usuario_alvo_id=alvo.id)

    role_alterado = "role" in campos_enviados and dados.role is not None and dados.role != alvo.role
    senha_redefinida = "nova_senha" in campos_enviados and dados.nova_senha is not None

    # Todas as validações passaram: mutação atômica do agregado
    if "nome_completo" in campos_enviados and dados.nome_completo is not None:
        alvo.nome_completo = dados.nome_completo
    if "username" in campos_enviados and dados.username is not None:
        alvo.username = dados.username
    if role_alterado and dados.role is not None:
        alvo.role = dados.role
    if "ativo" in campos_enviados and dados.ativo is not None:
        alvo.ativo = dados.ativo
    if "gerente_id" in campos_enviados:
        alvo.gerente_id = dados.gerente_id
    if "cargo_funcional" in campos_enviados:
        alvo.cargo_funcional = dados.cargo_funcional
    if "data_admissao" in campos_enviados:
        alvo.data_admissao = dados.data_admissao
    if senha_redefinida and dados.nova_senha is not None:
        alvo.senha_hash = gerar_hash_senha(dados.nova_senha)
    if role_alterado or senha_redefinida:
        alvo.token_version += 1

    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="Usuario",
        entidade_id=alvo.id,
        acao="ATUALIZAR_USUARIO",
        ator_id=ator.id,
        detalhes={
            "campos_alterados": sorted(campos_enviados - {"nova_senha"}),
            "senha_redefinida": dados.nova_senha is not None,
        },
    )
    session.commit()
    session.refresh(alvo)
    return alvo


def desativar_usuario_admin(
    session: Session,
    *,
    ator: Usuario,
    usuario_id: int,
) -> Usuario:
    """Desativa conta funcional via DELETE REST respeitando travas de segurança."""
    _exigir_admin(ator)

    alvo = buscar_usuario_por_id(session, usuario_id)
    if alvo is None:
        raise RecursoNaoEncontradoError("Usuário não encontrado.")

    if ator.id == alvo.id:
        raise RegraDeNegocioError("Não é permitido desativar a própria conta administrativa.")

    if (
        alvo.role == Role.ADMIN
        and alvo.ativo
        and contar_admins_ativos(session, ignorar_id=alvo.id) == 0
    ):
        raise RegraDeNegocioError("O sistema deve manter ao menos um administrador ativo.")

    alvo.ativo = False
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="Usuario",
        entidade_id=alvo.id,
        acao="DESATIVAR_USUARIO",
        ator_id=ator.id,
        detalhes={"codigo": alvo.codigo, "username": alvo.username, "ativo": False},
    )
    session.commit()
    session.refresh(alvo)
    return alvo
