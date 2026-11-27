"""Testes automatizados de arquitetura e fronteiras de camadas (Clean Architecture)."""

from __future__ import annotations

import ast
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1] / "app"

MODULOS_PROIBIDOS_NO_DOMINIO = {
    "fastapi",
    "sqlalchemy",
    "pydantic",
    "pydantic_settings",
    "reportlab",
    "pwdlib",
    "jwt",
    "app.api",
    "app.core.config",
    "app.core.database",
    "app.core.rate_limit",
    "app.core.security",
    "app.models",
    "app.pdf",
    "app.repositories",
    "app.schemas",
    "app.services",
}

MODULOS_PERMITIDOS_DE_REPOSITORIES_NA_API = {
    "app.repositories.query_utils",
}


def _extrair_modulos_importados(arquivo: Path) -> list[tuple[int, str]]:
    arvore = ast.parse(arquivo.read_text(encoding="utf-8"), filename=str(arquivo))
    importados: list[tuple[int, str]] = []
    for no in ast.walk(arvore):
        if isinstance(no, ast.Import):
            for alias in no.names:
                importados.append((no.lineno, alias.name))
        elif isinstance(no, ast.ImportFrom) and no.module:
            importados.append((no.lineno, no.module))
    return importados


def _casa_prefixo_proibido(modulo: str, proibidos: set[str]) -> str | None:
    for proibido in proibidos:
        if modulo == proibido or modulo.startswith(f"{proibido}."):
            return proibido
    return None


def test_dominio_puro_nao_importa_frameworks_nem_camadas_externas() -> None:
    """Garante que app/domain/ permaneça livre de frameworks, ORM, HTTP e infraestrutura."""
    violacoes: list[str] = []
    for arquivo in sorted((APP_DIR / "domain").rglob("*.py")):
        for linha, modulo in _extrair_modulos_importados(arquivo):
            proibido = _casa_prefixo_proibido(modulo, MODULOS_PROIBIDOS_NO_DOMINIO)
            if proibido:
                rel = arquivo.relative_to(APP_DIR)
                violacoes.append(f"{rel}:{linha} importa '{modulo}' (proibido: '{proibido}')")
    assert not violacoes, "Violações de pureza no domínio:\n" + "\n".join(violacoes)


def test_routers_http_nao_acessam_repositorios_nem_sqlalchemy_diretamente() -> None:
    """Garante que routers em app/api/v1/ deleguem persistência a app/services/."""
    violacoes: list[str] = []
    for arquivo in sorted((APP_DIR / "api" / "v1").rglob("*.py")):
        for linha, modulo in _extrair_modulos_importados(arquivo):
            if modulo == "sqlalchemy" or modulo.startswith("sqlalchemy."):
                rel = arquivo.relative_to(APP_DIR)
                violacoes.append(f"{rel}:{linha} importa '{modulo}' (proibido: 'sqlalchemy')")
            elif (
                modulo == "app.repositories" or modulo.startswith("app.repositories.")
            ) and modulo not in MODULOS_PERMITIDOS_DE_REPOSITORIES_NA_API:
                rel = arquivo.relative_to(APP_DIR)
                violacoes.append(f"{rel}:{linha} importa '{modulo}' (proibido: 'app.repositories')")
    assert not violacoes, "Violações de camada nos routers HTTP:\n" + "\n".join(violacoes)


def test_codigo_de_producao_nao_utiliza_print() -> None:
    """Garante que nenhum módulo de produção use print() em vez de logging estruturado."""
    violacoes: list[str] = []
    for arquivo in sorted(APP_DIR.rglob("*.py")):
        arvore = ast.parse(arquivo.read_text(encoding="utf-8"), filename=str(arquivo))
        for no in ast.walk(arvore):
            if isinstance(no, ast.Call) and isinstance(no.func, ast.Name) and no.func.id == "print":
                rel = arquivo.relative_to(APP_DIR)
                violacoes.append(f"{rel}:{no.lineno} chama print()")
    assert not violacoes, "Chamadas print() encontradas em app/:\n" + "\n".join(violacoes)
