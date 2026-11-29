#!/usr/bin/env python3
"""Utilidades compartidas por los scripts de operación de la red RGH."""

import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "wallets"))

from rghwallet.rpc import RPCError, MultiChainRPC  # noqa: E402

ENV_FILE = ROOT / "infra" / ".env"
STATE_FILE = ROOT / "runtime" / "state.json"
EVIDENCE_DIR = ROOT / "evidence"

SERVICES = [
    {"name": "node1", "kind": "node", "port": 18570, "password": "NODE1_RPC_PASSWORD"},
    {"name": "node2", "kind": "node", "port": 18571, "password": "NODE2_RPC_PASSWORD"},
    {"name": "node3", "kind": "node", "port": 18572, "password": "NODE3_RPC_PASSWORD"},
    {"name": "node4", "kind": "node", "port": 18573, "password": "NODE4_RPC_PASSWORD"},
    {"name": "node5", "kind": "node", "port": 18574, "password": "NODE5_RPC_PASSWORD"},
    {"name": "wallet-alice", "kind": "wallet", "port": 18580, "password": "ALICE_RPC_PASSWORD",
     "web": "http://127.0.0.1:8091", "wallet_id": "alice"},
    {"name": "wallet-bob", "kind": "wallet", "port": 18581, "password": "BOB_RPC_PASSWORD",
     "web": "http://127.0.0.1:8092", "wallet_id": "bob"},
]

ASSET = "RGH"
CHAIN = "rghchain"


def load_env():
    if not ENV_FILE.exists():
        raise SystemExit(
            "Falta infra/.env. Ejecuta primero: python3 scripts/gen_secrets.py"
        )
    values = {}
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def clients():
    env = load_env()
    result = {}
    for service in SERVICES:
        result[service["name"]] = MultiChainRPC(
            host="127.0.0.1",
            port=service["port"],
            user=env.get("RPC_USER", "rghrpc"),
            password=env.get(service["password"], ""),
            timeout=30,
        )
    return result


def http_json(url, timeout=10, headers=None):
    request = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def http_post_json(url, payload, timeout=15, headers=None):
    merged = {"Content-Type": "application/json"}
    merged.update(headers or {})
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=merged,
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def wait_for(description, predicate, timeout=180, interval=2, quiet=False):
    deadline = time.time() + timeout
    last_error = None
    while time.time() < deadline:
        try:
            value = predicate()
            if value:
                return value
        except Exception as exc:  # noqa: BLE001 - se reintenta cualquier fallo transitorio
            last_error = exc
        time.sleep(interval)
    detail = f" Último error: {last_error}" if last_error else ""
    raise TimeoutError(f"Timeout esperando: {description}.{detail}")


def balance(client, asset=ASSET):
    for item in client.call("gettotalbalances") or []:
        if item.get("name") == asset:
            return int(item.get("qty", 0))
    return 0


def asset_info(client, asset=ASSET):
    try:
        assets = client.call("listassets", asset) or []
    except RPCError as exc:
        if exc.code == -708:  # activo inexistente
            return None
        raise
    for item in assets:
        if item.get("name") == asset:
            return item
    return None


def node_address(client):
    addresses = client.call("getaddresses") or []
    return addresses[0] if addresses else None


def write_json(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, default=str) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)
    return path


def load_state():
    if not STATE_FILE.exists():
        raise SystemExit(
            "Falta runtime/state.json. Ejecuta `make up` o `make init` primero."
        )
    return json.loads(STATE_FILE.read_text(encoding="utf-8"))


def print_table(headers, rows):
    widths = [len(str(header)) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(str(cell)))
    line = "  ".join(str(header).ljust(widths[index]) for index, header in enumerate(headers))
    print(line)
    print("  ".join("-" * width for width in widths))
    for row in rows:
        print("  ".join(str(cell).ljust(widths[index]) for index, cell in enumerate(row)))


def docker_compose_ps():
    import subprocess

    try:
        completed = subprocess.run(
            ["docker", "compose", "-f", str(ROOT / "infra" / "docker-compose.yml"),
             "ps", "--format", "json"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=30,
        )
        if completed.returncode != 0:
            return {"error": completed.stderr.strip()}
        rows = []
        for line in completed.stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                parsed = json.loads(line)
            except ValueError:
                continue
            if isinstance(parsed, list):
                rows.extend(parsed)
            else:
                rows.append(parsed)
        return rows
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)}
