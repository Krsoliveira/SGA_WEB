"""Aplicação programática de V*.sql nos testes de integração PostgreSQL."""

from pathlib import Path

from sqlalchemy.engine import Connection, Engine

_FLYWAY_SQL_DIR = Path(__file__).resolve().parents[1] / "flyway" / "sql"


def listar_migracoes_versionadas() -> list[Path]:
    """Retorna arquivos V*.sql em ordem lexicográfica (V001, V002, …)."""
    return sorted(_FLYWAY_SQL_DIR.glob("V*.sql"), key=lambda p: p.name)


def aplicar_migracoes_versionadas(connection: Connection) -> None:
    """Executa cada V*.sql no banco associado à conexão SQLAlchemy."""
    dbapi = connection.connection.dbapi_connection
    if dbapi is None:
        msg = "Conexão DBAPI indisponível para aplicar migrações Flyway."
        raise RuntimeError(msg)
    for caminho in listar_migracoes_versionadas():
        script = caminho.read_text(encoding="utf-8")
        dbapi.execute(script)


def aplicar_migracoes_versionadas_em_engine(engine: Engine) -> None:
    """Conveniência: aplica V*.sql dentro de uma transação."""
    with engine.begin() as conn:
        aplicar_migracoes_versionadas(conn)
