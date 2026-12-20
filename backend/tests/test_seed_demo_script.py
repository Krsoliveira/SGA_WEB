import importlib.util
from pathlib import Path
from types import ModuleType

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.cli import executar_seed_admin
from app.core.rate_limit import login_rate_limiter
from tests.helpers import SENHA_PADRAO

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "seed-demo-cadastros.py"


def _carregar_modulo_seed() -> ModuleType:
    spec = importlib.util.spec_from_file_location("seed_demo_cadastros", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_popular_demo_cria_cenario_completo_e_eh_idempotente(
    api_client: TestClient,
    db_session: Session,
) -> None:
    modulo = _carregar_modulo_seed()
    executar_seed_admin(
        db_session,
        env={
            "SGA_ADMIN_CODIGO": "ADM-001",
            "SGA_ADMIN_USERNAME": "admin.inicial",
            "SGA_ADMIN_NOME": "Administrador Demo",
            "SGA_ADMIN_SENHA": SENHA_PADRAO,
        },
    )

    resumo_1 = modulo.popular_demo(
        api_client,
        api_base="/api/v1",
        admin_identificadores=["admin.inicial", "ADM-001"],
        admin_senha=SENHA_PADRAO,
        demo_senha=SENHA_PADRAO,
        ano=2026,
    )
    assert resumo_1 == {
        "categorias": 3,
        "catalogo": 5,
        "filiais": 4,
        "usuarios_demo": 3,
        "auditorias": 8,
    }

    # Limpa apenas o rate limit em memória do TestClient antes da 2ª execução (mesmo IP sintético).
    login_rate_limiter.limpar()
    resumo_2 = modulo.popular_demo(
        api_client,
        api_base="/api/v1",
        admin_identificadores=["admin.inicial", "ADM-001"],
        admin_senha=SENHA_PADRAO,
        demo_senha=SENHA_PADRAO,
        ano=2026,
    )
    assert resumo_2 == resumo_1

    login_rate_limiter.limpar()
    login_ger = api_client.post(
        "/api/v1/auth/login",
        json={"identificador": "rafael.monteiro", "senha": SENHA_PADRAO},
    )
    assert login_ger.status_code == 200
    headers = {"Authorization": f"Bearer {login_ger.json()['access_token']}"}

    dashboard = api_client.get("/api/v1/dashboard/resumo", headers=headers)
    assert dashboard.status_code == 200
    dados = dashboard.json()
    assert dados["total"] == 8
    assert dados["em_elaboracao"] == 2
    assert dados["pendente_revisao"] == 2
    assert dados["aprovado"] == 1
    assert dados["concluido"] == 3
    assert dados["pendencias_abertas"] == 3
    assert dados["total_recuperado"] == "48500.00"

    filiais = api_client.get("/api/v1/filiais?page=1&size=20", headers=headers)
    assert filiais.status_code == 200
    assert filiais.json()["total"] == 4

    categorias = api_client.get("/api/v1/categorias?page=1&size=20", headers=headers)
    assert categorias.status_code == 200
    assert categorias.json()["total"] == 3

    catalogo = api_client.get("/api/v1/catalogo-atividades-padrao?page=1&size=20", headers=headers)
    assert catalogo.status_code == 200
    assert catalogo.json()["total"] == 5

    # Valida que a auditoria em revisão da Unidade Sul tem anotações nos 3 estados.
    lista_aud = api_client.get(
        "/api/v1/auditorias?page=1&size=20&status=PENDENTE_REVISAO",
        headers=headers,
    )
    assert lista_aud.status_code == 200
    aud_sul = next(i for i in lista_aud.json()["items"] if i["filial_nome"] == "Unidade Sul")
    detalhe_sul = api_client.get(f"/api/v1/auditorias/{aud_sul['id']}", headers=headers).json()
    atividade_id = detalhe_sul["atividades"][0]["id"]
    anotacoes = api_client.get(
        f"/api/v1/auditorias/{aud_sul['id']}/atividades/{atividade_id}/anotacoes?page=1&size=20",
        headers=headers,
    )
    assert anotacoes.status_code == 200
    situacoes = {a["situacao"] for a in anotacoes.json()["items"]}
    assert situacoes == {"ABERTA", "RESPONDIDA", "SANADA"}

    matriz = api_client.get("/api/v1/planejamento-anual?ano=2026", headers=headers)
    assert matriz.status_code == 200
    assert len(matriz.json()["itens"]) == 4
    assert matriz.json()["total_planejado"] == 13

    cronograma = api_client.get("/api/v1/cronograma?page=1&size=20&ano=2026", headers=headers)
    assert cronograma.status_code == 200
    assert cronograma.json()["total"] == 6


def test_seed_demo_recusa_ambiente_producao(monkeypatch: pytest.MonkeyPatch) -> None:
    modulo = _carregar_modulo_seed()
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("SGA_ADMIN_SENHA", SENHA_PADRAO)
    assert modulo.main([]) == 1
