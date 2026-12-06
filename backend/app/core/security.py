from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from jwt import InvalidTokenError
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

from app.core.config import Settings
from app.core.errors import NaoAutenticadoError
from app.domain.enums import Role

PASSWORD_HASHER = PasswordHash((Argon2Hasher(),))
# Hash Argon2id pré-computado na inicialização para mitigar enumeração de contas por timing
_DUMMY_PASSWORD_HASH = PASSWORD_HASHER.hash("sga_dummy_constant_time_verification_secret_value")

MENSAGEM_CREDENCIAIS_INVALIDAS = "Credenciais inválidas."


@dataclass(frozen=True, slots=True)
class TokenPayload:
    usuario_id: int
    role: Role
    token_version: int
    issued_at: datetime
    expires_at: datetime


def gerar_hash_senha(senha_plana: str) -> str:
    """Gera hash Argon2id seguro para armazenamento irreversível de senha."""
    return PASSWORD_HASHER.hash(senha_plana)


def verificar_senha(senha_plana: str, senha_hash: str) -> bool:
    """Verifica senha contra hash Argon2id existente."""
    return PASSWORD_HASHER.verify(senha_plana, senha_hash)


def verificar_senha_tempo_constante(senha_plana: str, senha_hash: str | None) -> bool:
    """Executa verificação Argon2id sempre, evitando vazamento de existência de conta por tempo."""
    alvo_hash = senha_hash if senha_hash is not None else _DUMMY_PASSWORD_HASH
    valida = PASSWORD_HASHER.verify(senha_plana, alvo_hash)
    return valida and senha_hash is not None


def criar_access_token(
    *,
    usuario_id: int,
    role: Role,
    settings: Settings,
    token_version: int = 0,
    agora: datetime | None = None,
) -> tuple[str, int]:
    """Emite JWT assinado com iss, aud, versao (tv) e expiração explícita."""
    instante_atual = agora or datetime.now(UTC)
    expires_delta = timedelta(minutes=settings.access_token_expire_minutes)
    expira_em = instante_atual + expires_delta

    claims = {
        "sub": str(usuario_id),
        "role": str(role),
        "tv": token_version,
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "iat": int(instante_atual.timestamp()),
        "exp": int(expira_em.timestamp()),
    }
    token = jwt.encode(
        claims,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )
    return token, int(expires_delta.total_seconds())


def decodificar_access_token(token: str, settings: Settings) -> TokenPayload:
    """Valida assinatura, iss, aud, expiração e formato estrutural do JWT."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
            issuer=settings.jwt_issuer,
            audience=settings.jwt_audience,
            options={"require": ["sub", "role", "tv", "iss", "aud", "iat", "exp"]},
        )
    except InvalidTokenError as exc:
        raise NaoAutenticadoError("Sessão inválida ou expirada. Faça login novamente.") from exc

    sub_raw = payload.get("sub")
    role_raw = payload.get("role")
    tv_raw = payload.get("tv")
    iat_raw = payload.get("iat")
    exp_raw = payload.get("exp")

    if not isinstance(sub_raw, str) or not sub_raw.isdigit():
        raise NaoAutenticadoError("Token de autenticação malformado.")

    usuario_id = int(sub_raw)
    if usuario_id <= 0:
        raise NaoAutenticadoError("Token de autenticação malformado.")

    try:
        role = Role(str(role_raw))
    except ValueError as exc:
        raise NaoAutenticadoError("Perfil de acesso inválido no token.") from exc

    if not isinstance(tv_raw, int) or isinstance(tv_raw, bool) or tv_raw < 0:
        raise NaoAutenticadoError("Versão de credencial inválida no token.")

    if not isinstance(iat_raw, int) or not isinstance(exp_raw, int):
        raise NaoAutenticadoError("Carimbos de tempo inválidos no token.")

    return TokenPayload(
        usuario_id=usuario_id,
        role=role,
        token_version=tv_raw,
        issued_at=datetime.fromtimestamp(iat_raw, tz=UTC),
        expires_at=datetime.fromtimestamp(exp_raw, tz=UTC),
    )
