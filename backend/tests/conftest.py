import os
from collections.abc import Generator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.orm import Session

from app.models import Base

BACKEND_ROOT = Path(__file__).resolve().parents[1]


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
        engine = create_engine(f"sqlite:///{db_file}", future=True)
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
