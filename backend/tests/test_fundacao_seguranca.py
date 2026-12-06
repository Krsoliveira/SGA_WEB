import pytest
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field, SecretStr, ValidationError
from sqlalchemy.pool import QueuePool

from app.core.config import Settings
from app.core.database import build_engine
from app.core.errors import LimiteDeRequisicoesError, NaoAutenticadoError
from app.main import create_app

VALID_SECRET = "chave_secreta_de_teste_com_mais_de_32_caracteres_seguros"
TEST_DB_URL = "postgresql+psycopg://sga_app:senha_teste@127.0.0.1:5432/sga_test"


def build_test_settings(**overrides: object) -> Settings:
    defaults: dict[str, object] = {
        "environment": "test",
        "debug": False,
        "database_url": TEST_DB_URL,
        "jwt_secret_key": SecretStr(VALID_SECRET),
        "cors_origins": ["http://localhost:5173"],
    }
    defaults.update(overrides)
    return Settings(**defaults)  # type: ignore[arg-type]


class FiltroExemplo(BaseModel):
    pagina: int = Field(ge=1)


def build_client_with_probe_routes() -> TestClient:
    app = create_app(build_test_settings())
    probe = APIRouter(prefix="/api/v1/probe")

    @probe.post("/validacao")
    def rota_validacao(payload: FiltroExemplo) -> dict[str, int]:
        return {"pagina": payload.pagina}

    @probe.get("/nao-autenticado")
    def rota_401() -> None:
        raise NaoAutenticadoError()

    @probe.get("/rate-limit")
    def rota_429() -> None:
        raise LimiteDeRequisicoesError(retry_after_seconds=45)

    @probe.get("/falha-interna")
    def rota_500() -> None:
        msg = "detalhe sensivel de conexao postgresql://admin:segredo@db"
        raise RuntimeError(msg)

    app.include_router(probe)
    return TestClient(app, raise_server_exceptions=False)


def test_health_retorna_200_e_cabecalhos_de_seguranca() -> None:
    client = TestClient(create_app(build_test_settings()))

    resposta = client.get("/api/v1/health")

    assert resposta.status_code == 200
    dados = resposta.json()
    assert dados["status"] == "ok"
    assert dados["service"] == "sga-api"
    assert "timestamp_utc" in dados
    assert resposta.headers["X-Content-Type-Options"] == "nosniff"
    assert resposta.headers["X-Frame-Options"] == "DENY"
    assert resposta.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert resposta.headers["Permissions-Policy"] == "camera=(), microphone=(), geolocation=()"
    assert (
        resposta.headers["Content-Security-Policy"] == "default-src 'none'; frame-ancestors 'none'"
    )
    assert resposta.headers["Cache-Control"] == "no-store"
    assert "Strict-Transport-Security" not in resposta.headers


def test_security_headers_middleware_asgi_producao_staging_docs_e_preservacao() -> None:
    app = create_app(build_test_settings(environment="production", debug=False))

    @app.get("/api/v1/probe/header-custom")
    def rota_header_custom() -> JSONResponse:
        return JSONResponse(
            {"ok": True},
            headers={"X-Frame-Options": "SAMEORIGIN", "Cache-Control": "private, max-age=60"},
        )

    with TestClient(app) as client:
        resposta = client.get("/api/v1/probe/header-custom")

    assert resposta.status_code == 200
    assert resposta.headers["X-Content-Type-Options"] == "nosniff"
    assert resposta.headers["X-Frame-Options"] == "SAMEORIGIN"
    assert resposta.headers["Cache-Control"] == "private, max-age=60"
    assert resposta.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert resposta.headers["Permissions-Policy"] == "camera=(), microphone=(), geolocation=()"
    assert (
        resposta.headers["Content-Security-Policy"] == "default-src 'none'; frame-ancestors 'none'"
    )
    assert resposta.headers["Strict-Transport-Security"] == "max-age=63072000; includeSubDomains"

    with TestClient(create_app(build_test_settings(environment="staging", debug=False))) as stg:
        resp_stg = stg.get("/api/v1/health")
    assert resp_stg.headers["Strict-Transport-Security"] == "max-age=63072000; includeSubDomains"

    with TestClient(create_app(build_test_settings(environment="test"))) as dev_client:
        resp_docs = dev_client.get("/api/v1/docs")
    assert resp_docs.status_code == 200
    assert "Content-Security-Policy" not in resp_docs.headers


def test_build_engine_configura_pool_postgresql_e_suporta_sqlite() -> None:
    pg_engine = build_engine(TEST_DB_URL)
    try:
        assert isinstance(pg_engine.pool, QueuePool)
        assert pg_engine.pool.size() == 10
        assert pg_engine.pool._max_overflow == 20
        assert pg_engine.pool._recycle == 1800
    finally:
        pg_engine.dispose()

    sqlite_engine = build_engine("sqlite:///:memory:")
    try:
        assert sqlite_engine.dialect.name == "sqlite"
    finally:
        sqlite_engine.dispose()


def test_settings_recusa_segredo_curto_cors_curinga_e_debug_em_producao() -> None:
    with pytest.raises(ValidationError):
        build_test_settings(jwt_secret_key=SecretStr("curta"))

    with pytest.raises(ValidationError):
        build_test_settings(cors_origins=["*"])

    with pytest.raises(ValidationError):
        build_test_settings(environment="production", debug=True)


def test_rota_inexistente_retorna_problem_detail_404() -> None:
    client = build_client_with_probe_routes()

    resposta = client.get("/api/v1/rota-que-nao-existe")

    assert resposta.status_code == 404
    assert resposta.headers["content-type"].startswith("application/problem+json")
    corpo = resposta.json()
    assert corpo["type"].endswith("/recurso-nao-encontrado")
    assert corpo["status"] == 404
    assert corpo["instance"] == "/api/v1/rota-que-nao-existe"


def test_erro_validacao_retorna_problem_detail_422_com_campos() -> None:
    client = build_client_with_probe_routes()

    resposta = client.post("/api/v1/probe/validacao", json={"pagina": 0})

    assert resposta.status_code == 422
    assert resposta.headers["content-type"].startswith("application/problem+json")
    corpo = resposta.json()
    assert corpo["status"] == 422
    assert corpo["errors"][0]["field"] == "pagina"


def test_erros_401_429_e_500_preservam_cors_e_nao_vazam_detalhe_interno() -> None:
    client = build_client_with_probe_routes()
    origem_autorizada = {"Origin": "http://localhost:5173"}
    origem_desconhecida = {"Origin": "https://atacante.exemplo.com"}

    resp_401 = client.get("/api/v1/probe/nao-autenticado", headers=origem_autorizada)
    assert resp_401.status_code == 401
    assert resp_401.headers["WWW-Authenticate"] == "Bearer"
    assert resp_401.headers["Access-Control-Allow-Origin"] == "http://localhost:5173"

    resp_429 = client.get("/api/v1/probe/rate-limit", headers=origem_autorizada)
    assert resp_429.status_code == 429
    assert resp_429.headers["Retry-After"] == "45"
    assert resp_429.headers["Access-Control-Allow-Origin"] == "http://localhost:5173"

    resp_500 = client.get("/api/v1/probe/falha-interna", headers=origem_autorizada)
    assert resp_500.status_code == 500
    assert resp_500.headers["content-type"].startswith("application/problem+json")
    assert resp_500.headers["Access-Control-Allow-Origin"] == "http://localhost:5173"
    assert resp_500.headers["X-Content-Type-Options"] == "nosniff"
    texto_500 = resp_500.text
    assert "segredo" not in texto_500
    assert "postgresql://" not in texto_500

    resp_cors_bloqueado = client.get("/api/v1/health", headers=origem_desconhecida)
    assert "Access-Control-Allow-Origin" not in resp_cors_bloqueado.headers
