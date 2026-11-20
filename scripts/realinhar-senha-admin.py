"""Atualiza o hash do admin inicial para coincidir com SGA_ADMIN_SENHA do .env."""
from __future__ import annotations

import os
import sys
from pathlib import Path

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
    senha = os.environ.get("SGA_ADMIN_SENHA", "")
    if not senha:
        print("SGA_ADMIN_SENHA ausente no .env", file=sys.stderr)
        return 1

    candidatos = [
        os.environ.get("SGA_ADMIN_USERNAME", "").strip(),
        os.environ.get("SGA_ADMIN_CODIGO", "").strip(),
        "admin.inicial",
        "ADM-001",
    ]
    candidatos = [c for c in candidatos if c]

    sys.path.insert(0, str(RAIZ / "backend"))
    from app.core.database import get_session_factory
    from app.core.security import gerar_hash_senha
    from app.repositories.usuarios_repo import buscar_usuario_por_identificador

    session_factory = get_session_factory()
    with session_factory() as session:
        usuario = None
        for ident in candidatos:
            usuario = buscar_usuario_por_identificador(session, ident)
            if usuario is not None:
                break
        if usuario is None:
            print("Nenhum admin encontrado no banco (tente seed-admin após ajustar a senha no .env).", file=sys.stderr)
            return 1
        usuario.senha_hash = gerar_hash_senha(senha)
        username_ok = usuario.username
        session.commit()
    print(f"Senha do admin ({username_ok}) alinhada ao .env.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())