from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.api.authorization import GestorOrganizacionalDep, require_roles
from app.api.deps import get_current_user
from app.core.errors import register_exception_handlers
from app.domain.enums import Role
from app.models.entities import Usuario


def test_require_roles_bloqueia_auditor_em_rota_admin() -> None:
    auditor = Usuario(
        id=1,
        codigo="A1",
        nome_completo="A",
        username="a",
        senha_hash="x",
        role=Role.AUDITOR,
        ativo=True,
        gerente_id=None,
    )

    app = FastAPI()
    register_exception_handlers(app)
    DepAdmin = Annotated[Usuario, Depends(require_roles(Role.ADMIN))]

    @app.get("/admin-only")
    def rota(_: DepAdmin) -> dict[str, str]:
        return {"ok": "true"}

    app.dependency_overrides[get_current_user] = lambda: auditor
    client = TestClient(app)
    resp = client.get("/admin-only")
    assert resp.status_code == 403
    assert resp.headers["content-type"].startswith("application/problem+json")


def test_gestor_organizacional_permite_manager() -> None:
    gerente = Usuario(
        id=2,
        codigo="G1",
        nome_completo="G",
        username="g",
        senha_hash="x",
        role=Role.MANAGER,
        ativo=True,
        gerente_id=None,
    )

    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/gestor")
    def rota(_: GestorOrganizacionalDep) -> dict[str, str]:
        return {"ok": "true"}

    app.dependency_overrides[get_current_user] = lambda: gerente
    assert TestClient(app).get("/gestor").status_code == 200
