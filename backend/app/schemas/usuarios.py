import re
from datetime import date, datetime

from pydantic import Field, field_validator

from app.domain.enums import Role
from app.schemas.common import OrmOutputSchema, StrictRawPasswordSchema

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128
PADRAO_USERNAME = re.compile(r"^[A-Za-z0-9._-]+$")
PADRAO_CODIGO = re.compile(r"^[A-Za-z0-9._-]+$")


def _normalizar_cargo_funcional(valor: str | None) -> str | None:
    if valor is None:
        return None
    limpo = valor.strip()
    return limpo or None


def validar_forca_senha(senha: str) -> str:
    """Exige comprimento mínimo e presença de letra e algarismo sem remover espaços."""
    if len(senha) < MIN_PASSWORD_LENGTH:
        msg = f"A senha deve conter no mínimo {MIN_PASSWORD_LENGTH} caracteres."
        raise ValueError(msg)
    if len(senha) > MAX_PASSWORD_LENGTH:
        msg = f"A senha deve conter no máximo {MAX_PASSWORD_LENGTH} caracteres."
        raise ValueError(msg)
    tem_letra = any(ch.isalpha() for ch in senha)
    tem_digito = any(ch.isdigit() for ch in senha)
    if not (tem_letra and tem_digito):
        raise ValueError("A senha deve conter ao menos uma letra e um número.")
    return senha


class UsuarioOutput(OrmOutputSchema):
    id: int
    codigo: str
    nome_completo: str
    username: str
    role: Role
    ativo: bool
    gerente_id: int | None
    cargo_funcional: str | None = None
    data_admissao: date | None = None
    criado_em: datetime


class UsuarioCreateRequest(StrictRawPasswordSchema):
    codigo: str = Field(..., min_length=2, max_length=50)
    nome_completo: str = Field(..., min_length=3, max_length=120)
    username: str = Field(..., min_length=3, max_length=60)
    senha: str = Field(..., min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH)
    role: Role = Role.AUDITOR
    gerente_id: int | None = Field(default=None, gt=0)
    ativo: bool = True
    cargo_funcional: str | None = Field(default=None, max_length=100)
    data_admissao: date | None = None

    @field_validator("codigo")
    @classmethod
    def normalizar_codigo(cls, valor: str) -> str:
        limpo = valor.strip().upper()
        if len(limpo) < 2 or not PADRAO_CODIGO.match(limpo):
            raise ValueError("Código funcional inválido: use letras, números, '.', '_' ou '-'.")
        return limpo

    @field_validator("nome_completo")
    @classmethod
    def normalizar_nome(cls, valor: str) -> str:
        limpo = valor.strip()
        if len(limpo) < 3:
            raise ValueError("Nome completo deve possuir ao menos 3 caracteres.")
        return limpo

    @field_validator("username")
    @classmethod
    def normalizar_username(cls, valor: str) -> str:
        limpo = valor.strip().lower()
        if len(limpo) < 3 or not PADRAO_USERNAME.match(limpo):
            raise ValueError("Username inválido: use letras, números, '.', '_' ou '-'.")
        return limpo

    @field_validator("senha")
    @classmethod
    def validar_senha_criacao(cls, valor: str) -> str:
        return validar_forca_senha(valor)

    @field_validator("cargo_funcional")
    @classmethod
    def normalizar_cargo(cls, valor: str | None) -> str | None:
        return _normalizar_cargo_funcional(valor)


class UsuarioAdminUpdateRequest(StrictRawPasswordSchema):
    nome_completo: str | None = Field(default=None, min_length=3, max_length=120)
    username: str | None = Field(default=None, min_length=3, max_length=60)
    role: Role | None = None
    gerente_id: int | None = Field(default=None, gt=0)
    ativo: bool | None = None
    cargo_funcional: str | None = Field(default=None, max_length=100)
    data_admissao: date | None = None
    nova_senha: str | None = Field(
        default=None, min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH
    )

    @field_validator("nome_completo")
    @classmethod
    def normalizar_nome(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        limpo = valor.strip()
        if len(limpo) < 3:
            raise ValueError("Nome completo deve possuir ao menos 3 caracteres.")
        return limpo

    @field_validator("username")
    @classmethod
    def normalizar_username(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        limpo = valor.strip().lower()
        if len(limpo) < 3 or not PADRAO_USERNAME.match(limpo):
            raise ValueError("Username inválido: use letras, números, '.', '_' ou '-'.")
        return limpo

    @field_validator("nova_senha")
    @classmethod
    def validar_nova_senha(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        return validar_forca_senha(valor)

    @field_validator("cargo_funcional")
    @classmethod
    def normalizar_cargo(cls, valor: str | None) -> str | None:
        return _normalizar_cargo_funcional(valor)
