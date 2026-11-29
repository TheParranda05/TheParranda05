#!/usr/bin/env python3
"""Inicializa la red RGH: espera a los 7 procesos, emite 1.000.000 RGH en la
wallet de Alice y deja el estado verificable en runtime/state.json.

Es idempotente: si el activo ya existe, no vuelve a emitir.
"""

import argparse
import sys
from datetime import datetime, timezone

from rgh_common import (ASSET, CHAIN, SERVICES, STATE_FILE, asset_info, balance,
                        clients, load_state, node_address, print_table, wait_for,
                        write_json)


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timeout", type=int, default=420)
    args = parser.parse_args()

    rpc = clients()

    print("[init] esperando a node1 (semilla)…")
    wait_for("RPC de node1", lambda: rpc["node1"].call("getinfo"), timeout=args.timeout)

    print("[init] esperando a los 5 nodos y las 2 wallets…")
    for name, client in rpc.items():
        wait_for(
            f"RPC de {name}",
            lambda c=client: c.call("getinfo"),
            timeout=args.timeout,
        )

    identities = {}
    for name in rpc:
        wait_for(
            f"dirección de {name}",
            lambda c=rpc[name]: node_address(c),
            timeout=120,
        )
        identities[name] = node_address(rpc[name])

    node_names = [item["name"] for item in SERVICES if item["kind"] == "node"]
    wallet_names = [item["name"] for item in SERVICES if item["kind"] == "wallet"]

    print("[init] verificando permisos de conexión…")
    expected = set(identities.values())

    def all_connected():
        granted = {
            entry.get("address")
            for entry in rpc["node1"].call("listpermissions", "connect") or []
        }
        return expected.issubset(granted)

    wait_for("permisos connect de los 7 participantes", all_connected, timeout=180)

    print("[init] verificando permisos de minería…")
    mine_addresses = {
        entry.get("address")
        for entry in rpc["node1"].call("listpermissions", "mine") or []
    }
    missing = [name for name in node_names if identities[name] not in mine_addresses]
    if missing:
        raise SystemExit(f"[init] nodos sin permiso mine: {missing}")

    alice = identities["wallet-alice"]
    bob = identities["wallet-bob"]
    if alice == bob:
        raise SystemExit("[init] las dos wallets comparten dirección; revisa los volúmenes")

    asset = asset_info(rpc["node1"])
    if asset is None:
        print(f"[init] emitiendo 1.000.000 {ASSET} en {alice}…")

        def issue():
            return rpc["node1"].call("issue", alice, ASSET, 1000000, 1)

        issue_txid = wait_for("emisión del activo RGH", issue, timeout=180)
        print(f"[init] issue txid: {issue_txid}")
        asset = wait_for(
            "confirmación del activo RGH",
            lambda: asset_info(rpc["node1"]),
            timeout=120,
        )
    else:
        issue_txid = asset.get("issuetxid")
        print(f"[init] el activo {ASSET} ya existe (issue {issue_txid}); no se reemite")

    if int(asset.get("issueqty", 0)) != 1000000:
        raise SystemExit(
            f"[init] suministro inesperado: {asset.get('issueqty')} (se esperaban 1.000.000)"
        )

    for name in wallet_names:
        try:
            rpc[name].call("subscribe", ASSET)
        except Exception:  # noqa: BLE001 - ya suscrito o aún sincronizando
            pass

    print("[init] esperando saldo de Alice…")
    wait_for(
        "saldo de 1.000.000 RGH en Alice",
        lambda: balance(rpc["wallet-alice"]) == 1000000,
        timeout=240,
    )

    previous = {}
    try:
        previous = load_state()
    except SystemExit:
        previous = {}

    state = {
        "generated_at": utc_now(),
        "chain": CHAIN,
        "asset": ASSET,
        "supply": "1000000",
        "issue_txid": issue_txid,
        "nodes": [
            {
                "name": name,
                "address": identities[name],
                "role": "semilla/admin/minero" if name == "node1" else "minero",
                "rpc_port": next(item["port"] for item in SERVICES if item["name"] == name),
            }
            for name in node_names
        ],
        "wallets": [
            {
                "name": name,
                "wallet_id": "alice" if name.endswith("alice") else "bob",
                "address": identities[name],
                "rpc_port": next(item["port"] for item in SERVICES if item["name"] == name),
                "web": next(item.get("web") for item in SERVICES if item["name"] == name),
            }
            for name in wallet_names
        ],
        "balances": {
            "wallet-alice": balance(rpc["wallet-alice"]),
            "wallet-bob": balance(rpc["wallet-bob"]),
        },
        "demo": previous.get("demo"),
    }
    write_json(STATE_FILE, state)

    rows = []
    for node in state["nodes"]:
        info = rpc[node["name"]].call("getinfo")
        rows.append([node["name"], node["address"], node["role"],
                     info.get("blocks"), info.get("connections")])
    print()
    print_table(["Nodo", "Dirección", "Rol", "Altura", "Pares"], rows)

    rows = []
    for wallet in state["wallets"]:
        rows.append([
            wallet["name"], wallet["address"], balance(rpc[wallet["name"]]),
            wallet["web"],
        ])
    print()
    print_table(["Wallet", "Dirección", "Saldo RGH", "UI"], rows)
    print()
    print(f"[init] estado escrito en runtime/state.json (issue {issue_txid})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
