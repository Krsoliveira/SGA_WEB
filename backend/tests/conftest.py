import os
from collections.abc import Generator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.database import get_db
from app.core.rate_limit import login_rate_limiter
from app.main import create_app
from app.models import Base

BACKEND_ROOT = Path(__file__).resolve().parents[1]
TEST_JWT_SECRET = "chave_exclusiva_de_testes_automatizados_sga_com_entropia_minima"


def _enable_sqlite_foreign_keys(engine: Engine) -> None:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection: object, _connection_record: object) -> None:
        cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def _build_alembic_config() -> Config:
    cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
    cfg.attributes["configure_logger"] = False
    return cfg


@pytest.fixture
def relational_engine(tmp_path: Path) -> Generator[Engine, None, None]:
    """Fornece engine relacional com FKs ativas (PostgreSQL no CI ou SQLite isolado local)."""
    external_db_url = os.getenv("TEST_DATABASE_URL", "").strip()
    if external_db_url:
        engine = create_engine(external_db_url, pool_pre_ping=True, future=True)
        with engine.begin() as conn:
            conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
        with engine.begin() as conn:
            cfg = _build_alembic_config()
            cfg.attributes["connection"] = conn
            command.upgrade(cfg, "head")
        try:
            yield engine
        finally:
            engine.dispose()
    else:
        db_file = tmp_path / "test_sga_integracao.sqlite3"
        engine = create_engine(
            f"sqlite:///{db_file}",
            future=True,
            connect_args={"check_same_thread": False},
        )
        _enable_sqlite_foreign_keys(engine)
        Base.metadata.create_all(engine)
        try:
            yield engine
        finally:
            engine.dispose()


@pytest.fixture
def db_session(relational_engine: Engine) -> Generator[Session, None, None]:
    with Session(relational_engine, expire_on_commit=False) as session:
        yield session


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
    return Settings(
        environment="test",
        debug=False,
        database_url=f"sqlite:///{tmp_path / 'unused_settings.sqlite3'}",
        jwt_secret_key=SecretStr(TEST_JWT_SECRET),
        cors_origins=["http://localhost:5173"],
        upload_dir=tmp_path / "uploads",
    )


@pytest.fixture
def api_client(
    relational_engine: Engine,
    test_settings: Settings,
) -> Generator[TestClient, None, None]:
    """Cliente HTTP integrado ao banco relacional de teste e com rate limiter isolado."""
    login_rate_limiter.limpar()
    testing_session_factory = sessionmaker(
        bind=relational_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    def _override_get_db() -> Generator[Session, None, None]:
        session = testing_session_factory()
        try:
            yield session
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    app = create_app(test_settings)
    app.dependency_overrides[get_db] = _override_get_db

    with TestClient(app) as client:
        yield client

    login_rate_limiter.limpar()
