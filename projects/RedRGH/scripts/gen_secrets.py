#!/usr/bin/env python3
"""Genera credenciales aleatorias para la red RGH y prepara runtime/.

- Escribe infra/.env (modo 600) solo si no existe, para no invalidar una red
  ya levantada. Usa --force para rotar credenciales (requiere recrear la red).
- Crea runtime/bootstrap/{requests,granted} y runtime/evidence.
"""

import argparse
import os
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT / "infra" / ".env"
KEYS = [
    "NODE1_RPC_PASSWORD",
    "NODE2_RPC_PASSWORD",
    "NODE3_RPC_PASSWORD",
    "NODE4_RPC_PASSWORD",
    "NODE5_RPC_PASSWORD",
    "ALICE_RPC_PASSWORD",
    "BOB_RPC_PASSWORD",
    "ALICE_BACKUP_TOKEN",
    "BOB_BACKUP_TOKEN",
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="rotar credenciales existentes")
    args = parser.parse_args()

    for directory in (
        ROOT / "runtime" / "bootstrap" / "requests",
        ROOT / "runtime" / "bootstrap" / "granted",
        ROOT / "runtime" / "evidence",
    ):
        directory.mkdir(parents=True, exist_ok=True)

    if ENV_FILE.exists() and not args.force:
        print(f"[secrets] {ENV_FILE.relative_to(ROOT)} ya existe; se conserva")
        return 0

    lines = [
        "# Generado por scripts/gen_secrets.py - NO versionar",
        "RPC_USER=rghrpc",
        "",
    ]
    for key in KEYS:
        lines.append(f"{key}={secrets.token_hex(24)}")

    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.chmod(ENV_FILE, 0o600)
    print(f"[secrets] credenciales generadas en {ENV_FILE.relative_to(ROOT)} (modo 600)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
