#!/usr/bin/env python3
"""Transferencia real entre las dos wallets externas: Alice → Bob.

En el primer arranque Alice posee 1.000.000 RGH. La demo envía 250.000 RGH a
Bob, espera confirmación y deja evidencia en evidence/transfer-demo.json.
Es idempotente: si ya existe una demo confirmada, no envía de nuevo.
"""

import argparse
import sys
from datetime import datetime, timezone

from rgh_common import (ASSET, EVIDENCE_DIR, STATE_FILE, balance, clients, load_state,
                        print_table, wait_for, write_json)

DEFAULT_AMOUNT = 250000


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--amount", type=int, default=DEFAULT_AMOUNT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    if args.amount <= 0:
        raise SystemExit("La cantidad debe ser positiva")

    state = load_state()
    rpc = clients()
    alice = rpc["wallet-alice"]
    bob = rpc["wallet-bob"]

    previous = state.get("demo") or {}
    if previous.get("txid") and not args.force:
        try:
            tx = alice.call("gettransaction", previous["txid"])
            if int(tx.get("confirmations", 0)) > 0:
                print(f"[demo] ya existe una transferencia confirmada: {previous['txid']}")
                print("[demo] usa --force para enviar otra")
                return 0
        except Exception:  # noqa: BLE001
            pass

    alice_balance = balance(alice)
    bob_before = balance(bob)
    if alice_balance < args.amount:
        raise SystemExit(
            f"Alice tiene {alice_balance} RGH; no puede enviar {args.amount}. "
            "Ejecuta `make reset && make up` para reiniciar la red."
        )

    bob_address = state["wallets"][1]["address"]
    print(f"[demo] Alice ({alice_balance} RGH) → Bob ({bob_before} RGH): {args.amount} RGH")
    txid = alice.call(
        "sendasset",
        bob_address,
        ASSET,
        args.amount,
        0,
        "Transferencia de demostración - fábrica agéntica RGH",
        "Bob",
    )
    print(f"[demo] txid: {txid}")
    print("[demo] esperando confirmación…")

    tx = wait_for(
        "confirmación de la transferencia",
        lambda: (lambda t: t if int(t.get("confirmations", 0)) >= 1 else None)(
            alice.call("gettransaction", txid)
        ),
        timeout=180,
        interval=2,
    )

    bob_after = wait_for(
        "saldo de Bob",
        lambda: (lambda value: value if value == bob_before + args.amount else None)(
            balance(bob)
        ),
        timeout=120,
    )
    alice_after = balance(alice)
    supply = int(state["supply"])

    if alice_after + bob_after != supply:
        raise SystemExit(
            f"La suma de saldos ({alice_after}+{bob_after}) no coincide con el suministro {supply}"
        )

    history = alice.call("listassettransactions", ASSET, False, 100) or []
    record = next((item for item in history if item.get("txid") == txid), {})
    addresses = record.get("addresses", {})

    evidence = {
        "generated_at": utc_now(),
        "txid": txid,
        "asset": ASSET,
        "amount": args.amount,
        "from": {"name": "Alice", "address": state["wallets"][0]["address"]},
        "to": {"name": "Bob", "address": bob_address},
        "confirmations": tx.get("confirmations"),
        "blockheight": tx.get("blockheight"),
        "blockhash": tx.get("blockhash"),
        "time": tx.get("time"),
        "addresses": addresses,
        "balances": {
            "alice_before": alice_balance,
            "alice_after": alice_after,
            "bob_before": bob_before,
            "bob_after": bob_after,
            "supply": supply,
        },
        "checks": {
            "alice_debited": addresses.get(state["wallets"][0]["address"]) == -args.amount,
            "bob_credited": addresses.get(bob_address) == args.amount,
            "supply_conserved": alice_after + bob_after == supply,
            "confirmed": int(tx.get("confirmations", 0)) >= 1,
        },
    }
    write_json(EVIDENCE_DIR / "transfer-demo.json", evidence)

    state["demo"] = {
        "txid": txid,
        "amount": args.amount,
        "from": state["wallets"][0]["address"],
        "to": bob_address,
        "at": utc_now(),
        "blockheight": tx.get("blockheight"),
        "blockhash": tx.get("blockhash"),
        "confirmations": tx.get("confirmations"),
    }
    state["balances"] = {"wallet-alice": alice_after, "wallet-bob": bob_after}
    write_json(STATE_FILE, state)

    print()
    print_table(
        ["Métrica", "Antes", "Después"],
        [
            ["Alice", alice_balance, alice_after],
            ["Bob", bob_before, bob_after],
            ["Suministro", supply, alice_after + bob_after],
        ],
    )
    print()
    print(f"[demo] confirmada en el bloque {tx.get('blockheight')} "
          f"({tx.get('confirmations')} confirmaciones)")
    print(f"[demo] evidencia: evidence/transfer-demo.json")
    if not all(evidence["checks"].values()):
        print("[demo] ADVERTENCIA: alguna comprobación falló", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
