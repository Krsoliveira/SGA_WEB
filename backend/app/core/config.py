from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

MIN_JWT_SECRET_LENGTH = 32


class Settings(BaseSettings):
    """Configurações validadas do ambiente para inicialização segura da API."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "SGA — Sistema de Gestão de Auditorias"
    app_version: str = "1.0.0"
    environment: Literal["development", "test", "staging", "production"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    database_url: str = Field(..., min_length=10)
    jwt_secret_key: SecretStr
    jwt_algorithm: Literal["HS256"] = "HS256"
    jwt_issuer: str = Field(default="sga-api", min_length=3, max_length=120)
    jwt_audience: str = Field(default="sga-web", min_length=3, max_length=120)
    access_token_expire_minutes: int = Field(default=30, ge=5, le=480)

    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )

    upload_dir: Path = Path("storage/uploads")
    upload_max_bytes: int = Field(default=10 * 1024 * 1024, ge=1024, le=50 * 1024 * 1024)

    @field_validator("database_url")
    @classmethod
    def validar_database_url(cls, valor: str) -> str:
        url = valor.strip()
        prefixos_validos = ("postgresql+psycopg://", "postgresql://", "sqlite")
        if not url.startswith(prefixos_validos):
            msg = "DATABASE_URL deve utilizar o driver PostgreSQL (postgresql+psycopg://)."
            raise ValueError(msg)
        return url

    @field_validator("jwt_secret_key")
    @classmethod
    def validar_jwt_secret_key(cls, valor: SecretStr) -> SecretStr:
        segredo = valor.get_secret_value().strip()
        if len(segredo) < MIN_JWT_SECRET_LENGTH:
            msg = f"JWT_SECRET_KEY deve possuir ao menos {MIN_JWT_SECRET_LENGTH} caracteres."
            raise ValueError(msg)
        return valor

    @field_validator("cors_origins")
    @classmethod
    def validar_cors_origins(cls, origens: list[str]) -> list[str]:
        normalizadas: list[str] = []
        for origem in origens:
            item = origem.strip().rstrip("/")
            if not item:
                continue
            if item == "*":
                msg = "CORS curinga ('*') não é permitido; especifique origens explícitas."
                raise ValueError(msg)
            if not item.startswith(("http://", "https://")):
                msg = f"Origem CORS inválida: '{item}'. Use esquema http:// ou https://."
                raise ValueError(msg)
            normalizadas.append(item)
        if not normalizadas:
            msg = "Ao menos uma origem confiável deve ser configurada em CORS_ORIGINS."
            raise ValueError(msg)
        return normalizadas

    @model_validator(mode="after")
    def bloquear_debug_em_producao(self) -> "Settings":
        if self.environment == "production" and self.debug:
            msg = "DEBUG=true é proibido quando ENVIRONMENT=production."
            raise ValueError(msg)
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Retorna a instância validada e cacheada das configurações."""
    return Settings()
