from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.errors import NaoAutenticadoError
from app.core.security import decodificar_access_token
from app.models.entities import Usuario
from app.repositories.usuarios_repo import buscar_usuario_por_id

bearer_scheme = HTTPBearer(auto_error=False)


def get_app_settings(request: Request) -> Settings:
    """Obtém as configurações vinculadas à instância da aplicação."""
    state_settings = getattr(request.app.state, "settings", None)
    if isinstance(state_settings, Settings):
        return state_settings
    return get_settings()


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> Usuario:
    """Valida token Bearer e garante que a conta autenticada permanece ativa no banco."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise NaoAutenticadoError()

    payload = decodificar_access_token(credentials.credentials, settings)
    usuario = buscar_usuario_por_id(session, payload.usuario_id)
    if usuario is None or not usuario.ativo:
        raise NaoAutenticadoError("Conta inexistente ou desativada.")
    if usuario.token_version != payload.token_version or usuario.role != payload.role:
        raise NaoAutenticadoError("Sessão revogada. Faça login novamente.")
    return usuario


DbSessionDep = Annotated[Session, Depends(get_db)]
SettingsDep = Annotated[Settings, Depends(get_app_settings)]
CurrentUserDep = Annotated[Usuario, Depends(get_current_user)]
