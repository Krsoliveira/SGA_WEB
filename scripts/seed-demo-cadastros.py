"""Cria filial, categoria e itens de catálogo para teste local (idempotente onde possível)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import httpx

RAIZ = Path(__file__).resolve().parents[1]
ENV_PATH = RAIZ / ".env"


def _load_dotenv() -> None:
    if not ENV_PATH.is_file():
        return
    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key.strip(), value)


def main() -> int:
    _load_dotenv()
    base = os.environ.get("SGA_API_BASE", "http://127.0.0.1:8000/api/v1")
    pwd = os.environ.get("SGA_ADMIN_SENHA", "")
    if not pwd:
        print("Defina SGA_ADMIN_SENHA no .env", file=sys.stderr)
        return 1

    identificadores = [
        os.environ.get("SGA_ADMIN_USERNAME", "").strip(),
        os.environ.get("SGA_ADMIN_CODIGO", "").strip(),
        "admin.inicial",
        "ADM-001",
    ]
    identificadores = [i for i in identificadores if i]

    with httpx.Client(timeout=30.0) as client:
        login = None
        for ident in identificadores:
            tentativa = client.post(f"{base}/auth/login", json={"identificador": ident, "senha": pwd})
            if tentativa.status_code == 200:
                login = tentativa
                break
        if login is None:
            print("Login falhou para todos os identificadores. Rode scripts/realinhar-senha-admin.py", file=sys.stderr)
            return 1
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        tipos = client.get(f"{base}/tipos-negocio", headers=headers, params={"page": 1, "size": 20})
        tipos.raise_for_status()
        items = tipos.json()["items"]
        geral = next((t for t in items if t["codigo"] == "GERAL"), items[0])
        tipo_id = geral["id"]

        categorias = client.get(f"{base}/categorias", headers=headers, params={"page": 1, "size": 100})
        categorias.raise_for_status()
        if not categorias.json()["items"]:
            resp = client.post(
                f"{base}/categorias", headers=headers, json={"nome": "Auditoria operacional"}
            )
            resp.raise_for_status()
            print(f"Categoria criada: id={resp.json()['id']}, codigo={resp.json().get('codigo')}")
        else:
            print("Categoria já existe — ignorando criação.")

        catalogo = client.get(
            f"{base}/catalogo-atividades-padrao",
            headers=headers,
            params={"page": 1, "size": 100, "tipo_negocio_id": tipo_id},
        )
        catalogo.raise_for_status()
        titulos_existentes = {i["titulo"] for i in catalogo.json()["items"]}
        catalogo_ids: list[int] = [i["id"] for i in catalogo.json()["items"]]
        for titulo in ("Conferência de caixa", "Estoque e validade", "Atendimento ao cliente"):
            if titulo in titulos_existentes:
                print(f"Catálogo já tem: {titulo}")
                continue
            resp = client.post(
                f"{base}/catalogo-atividades-padrao",
                headers=headers,
                json={"tipo_negocio_id": tipo_id, "titulo": titulo, "peso": "1.0"},
            )
            resp.raise_for_status()
            catalogo_ids.append(resp.json()["id"])
            print(f"Catálogo criado: {titulo}")

        if not catalogo_ids:
            print("Nenhum item de catálogo ativo — crie ao menos um antes da filial.", file=sys.stderr)
            return 1

        filiais = client.get(f"{base}/filiais", headers=headers, params={"page": 1, "size": 100})
        filiais.raise_for_status()
        if not filiais.json()["items"]:
            resp = client.post(
                f"{base}/filiais",
                headers=headers,
                json={
                    "nome": "Unidade Demo",
                    "cidade": "São Paulo",
                    "tipo_negocio_id": tipo_id,
                    "catalogo_padrao_ids": catalogo_ids,
                },
            )
            resp.raise_for_status()
            print(f"Filial criada: id={resp.json()['id']}, codigo={resp.json().get('codigo')}")
        else:
            print("Filial já existe — ignorando criação.")

    print("Pronto. Abra Nova auditoria no front (filial Demo + categoria).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())