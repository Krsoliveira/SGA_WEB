from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.common import StrictRawPasswordSchema
from app.schemas.usuarios import (
    MAX_PASSWORD_LENGTH,
    MIN_PASSWORD_LENGTH,
    UsuarioOutput,
    validar_forca_senha,
)


class LoginRequest(StrictRawPasswordSchema):
    identificador: str = Field(..., min_length=1, max_length=60)
    senha: str = Field(..., min_length=1, max_length=MAX_PASSWORD_LENGTH)

    @field_validator("identificador")
    @classmethod
    def normalizar_identificador(cls, valor: str) -> str:
        limpo = valor.strip()
        if not limpo:
            raise ValueError("Informe o código funcional ou username.")
        return limpo


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = Field(default="bearer")
    expires_in: int
    usuario: UsuarioOutput


class AlterarPropriaSenhaRequest(StrictRawPasswordSchema):
    senha_atual: str = Field(..., min_length=1, max_length=MAX_PASSWORD_LENGTH)
    nova_senha: str = Field(..., min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH)

    @field_validator("nova_senha")
    @classmethod
    def validar_nova(cls, valor: str) -> str:
        return validar_forca_senha(valor)

    @model_validator(mode="after")
    def impedir_mesma_senha(self) -> "AlterarPropriaSenhaRequest":
        if self.senha_atual == self.nova_senha:
            raise ValueError("A nova senha deve ser diferente da senha atual.")
        return self
