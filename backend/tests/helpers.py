from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import criar_access_token, gerar_hash_senha
from app.core.uuid_catalogo import gerar_uuid_catalogo
from app.domain.enums import Role, StatusPOP, TipoBlocoPOP
from app.models.base import utc_now
from app.models.entities import (
    POP,
    CatalogoAtividadePadrao,
    Categoria,
    Filial,
    PassoPOP,
    TipoNegocio,
    Usuario,
)

SENHA_PADRAO = "SenhaSegura123"


def criar_usuario(
    session: Session,
    *,
    codigo: str,
    username: str,
    role: Role,
    gerente_id: int | None = None,
    ativo: bool = True,
) -> Usuario:
    usuario = Usuario(
        codigo=codigo,
        username=username,
        nome_completo=f"Usuário {codigo}",
        senha_hash=gerar_hash_senha(SENHA_PADRAO),
        role=role,
        gerente_id=gerente_id,
        ativo=ativo,
    )
    session.add(usuario)
    session.commit()
    session.refresh(usuario)
    return usuario


def criar_categoria(session: Session, nome: str, *, ativa: bool = True) -> Categoria:
    categoria = Categoria(nome=nome, ativa=ativa)
    session.add(categoria)
    session.commit()
    session.refresh(categoria)
    return categoria


def garantir_tipo_negocio_geral(session: Session) -> TipoNegocio:
    existente = session.scalar(select(TipoNegocio).where(TipoNegocio.codigo == "GERAL"))
    if existente is not None:
        return existente
    tipo = TipoNegocio(codigo="GERAL", nome="Geral", ativa=True)
    session.add(tipo)
    session.commit()
    session.refresh(tipo)
    return tipo


def criar_catalogo_atividade(
    session: Session,
    *,
    tipo_negocio: TipoNegocio,
    titulo: str,
    descricao: str | None = None,
    peso: Decimal = Decimal("1.0"),
    ativa: bool = True,
) -> CatalogoAtividadePadrao:
    instante = utc_now()
    item = CatalogoAtividadePadrao(
        uuid=gerar_uuid_catalogo(),
        tipo_negocio_id=tipo_negocio.id,
        titulo=titulo,
        descricao=descricao,
        peso=peso,
        ativa=ativa,
        criado_em=instante,
        atualizado_em=instante,
    )
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


def criar_filial(session: Session, nome: str, *, ativa: bool = True) -> Filial:
    tipo = garantir_tipo_negocio_geral(session)
    filial = Filial(nome=nome, cidade="Curitiba", tipo_negocio_id=tipo.id, ativa=ativa)
    session.add(filial)
    session.commit()
    session.refresh(filial)
    return filial


def criar_pop(
    session: Session,
    *,
    categoria: Categoria,
    autor: Usuario,
    titulo: str,
    status: StatusPOP,
    passos: list[str] | None = None,
) -> POP:
    pop = POP(
        titulo=titulo,
        status=status,
        categoria_id=categoria.id,
        autor_id=autor.id,
        passos=[
            PassoPOP(tipo=TipoBlocoPOP.TEXTO, conteudo=texto, ordem=indice)
            for indice, texto in enumerate(passos or [], start=1)
        ],
    )
    session.add(pop)
    session.commit()
    session.refresh(pop)
    return pop


def headers_de(usuario: Usuario, settings: Settings) -> dict[str, str]:
    token, _ = criar_access_token(usuario_id=usuario.id, role=usuario.role, settings=settings)
    return {"Authorization": f"Bearer {token}"}


def abrir_auditoria(
    client: TestClient,
    headers: dict[str, str],
    *,
    categoria: Categoria,
    filial: Filial,
    data_inicio: str = "2026-05-10",
    realizado_por_id: int | None = None,
) -> dict[str, object]:
    corpo: dict[str, object] = {
        "categoria_id": categoria.id,
        "filial_id": filial.id,
        "data_inicio": data_inicio,
    }
    if realizado_por_id is not None:
        corpo["realizado_por_id"] = realizado_por_id
    resposta = client.post("/api/v1/auditorias", headers=headers, json=corpo)
    assert resposta.status_code == 201, resposta.text
    resultado: dict[str, object] = resposta.json()
    return resultado


def avaliar_e_submeter(
    client: TestClient,
    headers: dict[str, str],
    auditoria: dict[str, object],
) -> None:
    """Avalia todas as atividades como regulares e envia o relatório para revisão."""
    auditoria_id = auditoria["id"]
    atividades = auditoria["atividades"]
    assert isinstance(atividades, list)
    for atividade in atividades:
        resposta = client.patch(
            f"/api/v1/auditorias/{auditoria_id}/atividades/{atividade['id']}",
            headers=headers,
            json={"situacao": "SEM_IRREGULARIDADES"},
        )
        assert resposta.status_code == 200, resposta.text
    submissao = client.post(f"/api/v1/auditorias/{auditoria_id}/submeter", headers=headers)
    assert submissao.status_code == 200, submissao.text
