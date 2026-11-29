#!/usr/bin/env python3
"""Verificación de aceptación y recolección de evidencias de la red RGH.

Cada comprobación es ejecutable: consulta la cadena por RPC, las APIs de las
wallets por HTTP y el estado de Docker. Genera:
  - evidence/evidence-<timestamp>.json  (evidencia completa)
  - evidence/evidence-latest.json
  - evidence/INFORME-EVIDENCIAS.md
y devuelve código 1 si alguna comprobación falla.
"""

import argparse
import hashlib
import json
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from rgh_common import (ASSET, EVIDENCE_DIR, ROOT, SERVICES, asset_info, balance,
                        clients, docker_compose_ps, http_json, http_post_json,
                        load_state, node_address, print_table, write_json)
from rghwallet.rpc import RPCError

STATE = {"results": [], "snapshot": {}}


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def check(check_id, name, fn):
    try:
        detail = fn()
        STATE["results"].append({"id": check_id, "name": name, "ok": True, "detail": detail})
        print(f"  OK   {check_id:<26} {name}")
        return True
    except Exception as exc:  # noqa: BLE001
        STATE["results"].append({"id": check_id, "name": name, "ok": False, "detail": str(exc)})
        print(f"  FAIL {check_id:<26} {name}: {exc}")
        return False


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true", help="imprimir el JSON de evidencia")
    parser.add_argument("--allow-missing-docs", action="store_true")
    args = parser.parse_args()

    print("== Red RGH: verificación de aceptación ==")
    state = load_state()
    rpc = clients()

    # ------------------------------------------------------------- snapshot
    infos = {}
    for service in SERVICES:
        infos[service["name"]] = rpc[service["name"]].call("getinfo")
    params = rpc["node1"].call("getblockchainparams")
    addresses = {name: node_address(client) for name, client in rpc.items()}
    balances = {name: balance(client) for name, client in rpc.items()}
    asset = asset_info(rpc["node1"])
    peers = {name: rpc[name].call("getpeerinfo") or [] for name in rpc}

    node_names = [item["name"] for item in SERVICES if item["kind"] == "node"]
    wallet_names = [item["name"] for item in SERVICES if item["kind"] == "wallet"]
    heights = {name: int(infos[name].get("blocks", 0)) for name in node_names}
    demo = state.get("demo") or {}

    selected_params = {
        key: params.get(key)
        for key in (
            "chain-description", "protocol-version", "target-block-time",
            "mining-diversity", "mining-turnover", "setup-first-blocks",
            "anyone-can-connect", "anyone-can-send", "anyone-can-receive",
            "anyone-can-mine", "anyone-can-admin", "anyone-can-issue",
            "initial-block-reward", "native-currency-multiple",
        )
    }

    STATE["snapshot"] = {
        "generated_at": utc_now(),
        "chain": {
            "name": infos["node1"].get("chainname"),
            "description": infos["node1"].get("description"),
            "height": heights["node1"],
            "params": selected_params,
        },
        "nodes": [
            {
                "name": name,
                "address": addresses[name],
                "blocks": heights[name],
                "connections": int(infos[name].get("connections", 0)),
                "peers": len(peers[name]),
                "protocol_version": infos[name].get("protocolversion"),
                "node_address": infos[name].get("nodeaddress"),
            }
            for name in node_names
        ],
        "wallets": [
            {
                "name": name,
                "wallet_id": next(
                    item.get("wallet_id") for item in SERVICES if item["name"] == name
                ),
                "address": addresses[name],
                "balance": balances[name],
                "web": next(item.get("web") for item in SERVICES if item["name"] == name),
            }
            for name in wallet_names
        ],
        "asset": asset,
        "supply": int(asset.get("issueqty", 0)) if asset else 0,
        "docker": docker_compose_ps(),
    }

    # ----------------------------------------------------------- checks red
    def red_nodes():
        if len(node_names) != 5:
            raise AssertionError("no hay exactamente 5 nodos definidos")
        if min(heights.values()) < 1:
            raise AssertionError("algún nodo no ha minado bloques")
        if max(heights.values()) - min(heights.values()) > 2:
            raise AssertionError(f"alturas desalineadas: {heights}")
        weak = {name: infos[name].get("connections") for name in node_names
                if int(infos[name].get("connections", 0)) < 3}
        if weak:
            raise AssertionError(f"nodos con menos de 3 pares: {weak}")
        return {"heights": heights, "connections": {n: infos[n].get("connections") for n in node_names}}

    def red_params():
        expected = {
            "anyone-can-connect": False,
            "anyone-can-send": False,
            "anyone-can-receive": False,
            "anyone-can-mine": False,
            "anyone-can-admin": False,
            "anyone-can-issue": False,
        }
        wrong = {key: selected_params.get(key) for key, value in expected.items()
                 if selected_params.get(key) != value}
        if wrong:
            raise AssertionError(f"parámetros abiertos o incorrectos: {wrong}")
        if selected_params.get("target-block-time") != 5:
            raise AssertionError("target-block-time distinto de 5 s")
        if selected_params.get("mining-diversity") != 0.4:
            raise AssertionError("mining-diversity distinto de 0.4")
        return selected_params

    def red_miners():
        mine = {entry.get("address") for entry in rpc["node1"].call("listpermissions", "mine") or []}
        missing = [name for name in node_names if addresses[name] not in mine]
        if missing:
            raise AssertionError(f"nodos sin permiso mine: {missing}")
        admins = {entry.get("address") for entry in rpc["node1"].call("listpermissions", "admin") or []}
        if addresses["node1"] not in admins:
            raise AssertionError("node1 no figura como administrador")
        return {"miners": len(mine), "admin": addresses["node1"]}

    # --------------------------------------------------------- checks token
    def token_supply():
        if asset is None:
            raise AssertionError("el activo RGH no existe")
        if int(asset.get("issueqty", 0)) != 1000000:
            raise AssertionError(f"suministro {asset.get('issueqty')} != 1.000.000")
        if int(asset.get("multiple", 0)) != 1:
            raise AssertionError("RGH debería usar unidades enteras (multiple=1)")
        if asset.get("open"):
            raise AssertionError("el activo no debería ser reemisible")
        return {"issue_txid": asset.get("issuetxid"), "issueqty": asset.get("issueqty"),
                "assetref": asset.get("assetref")}

    def wallets_external():
        alice = addresses["wallet-alice"]
        bob = addresses["wallet-bob"]
        if alice == bob:
            raise AssertionError("las wallets comparten dirección")
        overlap = set(addresses[n] for n in node_names) & {alice, bob}
        if overlap:
            raise AssertionError(f"una wallet usa una dirección de nodo: {overlap}")
        if balances["wallet-alice"] + balances["wallet-bob"] != 1000000:
            raise AssertionError("los saldos de las wallets no suman 1.000.000")
        if any(balances[name] != 0 for name in node_names):
            raise AssertionError("algún nodo de consenso posee RGH")
        return {"alice": alice, "bob": bob,
                "alice_balance": balances["wallet-alice"],
                "bob_balance": balances["wallet-bob"],
                "node_balances": {name: balances[name] for name in node_names}}

    def keys_external():
        # Ningún nodo debe poder exportar la clave de Alice/Bob; la wallet sí.
        leaked = []
        for name in node_names:
            for wallet_name in wallet_names:
                try:
                    rpc[name].call("dumpprivkey", addresses[wallet_name])
                    leaked.append(f"{name}:{wallet_name}")
                except RPCError:
                    pass
        if leaked:
            raise AssertionError(f"claves de wallets disponibles en nodos: {leaked}")
        own = {}
        for wallet_name in wallet_names:
            key = rpc[wallet_name].call("dumpprivkey", addresses[wallet_name])
            if not key:
                raise AssertionError(f"{wallet_name} no puede exportar su propia clave")
            own[wallet_name] = "clave presente (no se registra)"
        return {"nodes_cannot_export_wallet_keys": True, "wallets_hold_keys": own}

    # ------------------------------------------------------ check transfer
    def transfer():
        txid = demo.get("txid")
        if not txid:
            raise AssertionError("no hay transferencia de demostración registrada")
        tx = rpc["wallet-alice"].call("gettransaction", txid)
        if int(tx.get("confirmations", 0)) < 1:
            raise AssertionError("la transferencia no está confirmada")
        history = rpc["wallet-alice"].call("listassettransactions", ASSET, False, 200) or []
        record = next((item for item in history if item.get("txid") == txid), None)
        if record is None:
            raise AssertionError("la transferencia no aparece en el historial del activo")
        addresses_tx = record.get("addresses") or {}
        alice = state["wallets"][0]["address"]
        bob = state["wallets"][1]["address"]
        if addresses_tx.get(alice) != -int(demo["amount"]):
            raise AssertionError(f"débito de Alice inesperado: {addresses_tx.get(alice)}")
        if addresses_tx.get(bob) != int(demo["amount"]):
            raise AssertionError(f"crédito de Bob inesperado: {addresses_tx.get(bob)}")
        if balances["wallet-alice"] + balances["wallet-bob"] != 1000000:
            raise AssertionError("la transferencia alteró el suministro total")
        return {
            "txid": txid,
            "amount": demo["amount"],
            "confirmations": tx.get("confirmations"),
            "blockheight": tx.get("blockheight"),
            "blockhash": tx.get("blockhash"),
            "addresses": addresses_tx,
        }

    # --------------------------------------------------------- check wallet
    def wallet_apis():
        checks = {}
        for service in SERVICES:
            if service["kind"] != "wallet":
                continue
            web = service["web"]
            overview = http_json(web + "/api/overview", timeout=15)
            history = http_json(web + "/api/history?limit=50", timeout=15)
            request = urllib.request.Request(web + "/api/qr.svg")
            with urllib.request.urlopen(request, timeout=15) as response:
                qr_ok = response.status == 200 and "svg" in response.headers.get("content-type", "")
            if overview["wallet"]["address"] != addresses[service["name"]]:
                raise AssertionError(f"{service['name']}: dirección inconsistente en la API")
            if not any(tx["txid"] == demo.get("txid") for tx in history["transactions"]):
                raise AssertionError(f"{service['name']}: la transferencia no aparece en su API")
            checks[service["name"]] = {
                "overview": "ok", "history": len(history["transactions"]),
                "qr_svg": qr_ok, "balance": overview["balance"]["asset"],
                "synced": overview["chain"]["synced"],
            }

        signature = http_post_json(
            "http://127.0.0.1:8091/api/sign", {"message": "Evidencia RGH"}
        )
        verified = http_post_json(
            "http://127.0.0.1:8092/api/verify",
            {
                "address": addresses["wallet-alice"],
                "signature": signature["signature"],
                "message": "Evidencia RGH",
            },
        )
        if not verified.get("valid"):
            raise AssertionError("la firma de Alice no verifica en la wallet de Bob")
        checks["firma"] = {"sign_ok": True, "verify_ok": True}
        return checks

    # ------------------------------------------------------- check artefactos
    def artifacts():
        core = [
            "README.md",
            "Makefile",
            "infra/docker-compose.yml",
            "infra/image/Dockerfile",
            "infra/wallet/Dockerfile",
            "scripts/bootstrap_chain.py",
            "scripts/demo_transfer.py",
            "scripts/grant-watcher.sh",
            "wallets/rghwallet/rpc.py",
            "wallets/rghwallet/service.py",
            "wallets/rghwallet/web.py",
            "wallets/rghwallet/static/index.html",
            "factory/workflow.js",
            "factory/roles/arquitecto-blockchain.md",
        ]
        missing = [path for path in core if not (ROOT / path).exists()]
        if missing:
            raise AssertionError(f"faltan artefactos: {missing}")
        optional = ["docs/memoria.docx", "docs/memoria.pdf", "evidence/transfer-demo.json",
                    "factory/evidence/workflow-run.json"]
        files = {}
        for path in core + [item for item in optional if (ROOT / item).exists()]:
            full = ROOT / path
            files[path] = {"sha256": sha256_file(full), "bytes": full.stat().st_size}
        return files

    def wallet_cli():
        base = ["docker", "compose", "-f", str(ROOT / "infra" / "docker-compose.yml"),
                "exec", "-T", "wallet-alice", "rgh-wallet"]
        results = {}
        for command in (["balance"], ["address"], ["status"], ["history", "--limit", "2"]):
            completed = subprocess.run(
                base + command, capture_output=True, text=True, timeout=40,
            )
            if completed.returncode != 0:
                raise AssertionError(
                    "CLI falló ({}): {}".format(" ".join(command), completed.stderr.strip())
                )
            results[command[0]] = json.loads(completed.stdout)
        expected = str(balances["wallet-alice"])
        if results["balance"].get("balance") != expected:
            raise AssertionError(
                f"CLI devolvió {results['balance'].get('balance')} y la API {expected}"
            )
        if results["address"].get("address") != addresses["wallet-alice"]:
            raise AssertionError("el CLI devolvió una dirección distinta a la API")
        if not results["history"].get("transactions"):
            raise AssertionError("el CLI no devolvió historial")
        return {
            "commands": sorted(results),
            "balance": results["balance"]["balance"],
            "address_match": True,
            "history_items": len(results["history"]["transactions"]),
        }

    def docker_state():
        rows = docker_compose_ps()
        if isinstance(rows, dict):
            raise AssertionError(f"docker compose ps falló: {rows.get('error')}")
        names = {row.get("Service") or row.get("Name") for row in rows}
        expected = {item["name"] for item in SERVICES}
        missing = expected - names
        if missing:
            raise AssertionError(f"servicios ausentes en docker compose ps: {missing}")
        not_running = [row.get("Name") for row in rows
                       if str(row.get("State", "")).lower() != "running"]
        if not_running:
            raise AssertionError(f"contenedores no running: {not_running}")
        return {"services": sorted(names), "count": len(rows)}

    def image_versions():
        result = {}
        for image in ("rgh/multichain:2.3.3", "rgh/wallet:1.0.0"):
            completed = subprocess.run(
                ["docker", "image", "inspect", "--format", "{{.Id}}", image],
                capture_output=True, text=True, timeout=20,
            )
            if completed.returncode != 0:
                raise AssertionError(f"imagen no construida: {image}")
            result[image] = completed.stdout.strip()
        return result

    print("\n[1] Red y consenso")
    check("red.5nodos", "5 nodos activos, sincronizados y con ≥3 pares", red_nodes)
    check("red.params", "Cadena permissionada con parámetros RGH", red_params)
    check("red.mineros", "Los 5 nodos tienen permiso de minería", red_miners)

    print("\n[2] Token RGH")
    check("token.suministro", "Activo RGH con suministro exacto de 1.000.000", token_supply)
    check("wallets.externas", "2 wallets externas con claves y saldos propios", wallets_external)
    check("claves.externas", "Los nodos no pueden exportar claves de las wallets", keys_external)

    print("\n[3] Transferencia y software")
    check("transferencia.demo", "Transferencia Alice→Bob confirmada y consistente", transfer)
    check("software.wallets", "API/UI, historial y QR operativos en ambas wallets", wallet_apis)
    check("software.cli", "CLI rgh-wallet operativa y consistente con la API", wallet_cli)

    print("\n[4] Entrega")
    check("entrega.artefactos", "Artefactos y evidencias presentes con hash", artifacts)
    check("entrega.docker", "Los 7 servicios están en ejecución", docker_state)
    check("entrega.imagenes", "Imágenes MultiChain y wallet construidas", image_versions)

    results = STATE["results"]
    ok = all(item["ok"] for item in results)
    generated = utc_now()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    evidence = {
        "project": "Red RGH — fábrica de software agéntica",
        "generated_at": generated,
        "ok": ok,
        "summary": {
            "total": len(results),
            "passed": sum(1 for item in results if item["ok"]),
            "failed": sum(1 for item in results if not item["ok"]),
        },
        "assertions": results,
        "state": state,
        "snapshot": STATE["snapshot"],
    }

    write_json(EVIDENCE_DIR / f"evidence-{stamp}.json", evidence)
    write_json(EVIDENCE_DIR / "evidence-latest.json", evidence)

    rows = [[item["id"], item["name"], "OK" if item["ok"] else "FALLA", item["detail"]]
            for item in results]
    print()
    print_table(["ID", "Verificación", "Resultado", "Detalle"], rows)

    md = build_markdown(evidence)
    (EVIDENCE_DIR / "INFORME-EVIDENCIAS.md").write_text(md, encoding="utf-8")

    print()
    print(f"Evidencia: evidence/evidence-{stamp}.json")
    print(f"Informe:   evidence/INFORME-EVIDENCIAS.md")
    print(f"Resultado: {evidence['summary']['passed']}/{evidence['summary']['total']} comprobaciones OK")

    if args.json:
        print(json.dumps(evidence, indent=2, ensure_ascii=False, default=str))

    return 0 if ok else 1


def build_markdown(evidence):
    snapshot = evidence["snapshot"]
    lines = [
        "# Informe de evidencias — Red RGH",
        "",
        f"Generado: **{evidence['generated_at']}**  ",
        f"Resultado global: **{'APROBADO' if evidence['ok'] else 'CON FALLAS'}** "
        f"({evidence['summary']['passed']}/{evidence['summary']['total']} comprobaciones).",
        "",
        "## 1. Comprobaciones de aceptación",
        "",
        "| ID | Verificación | Resultado | Detalle |",
        "| --- | --- | --- | --- |",
    ]
    for item in evidence["assertions"]:
        detail = str(item["detail"]).replace("|", "\\|").replace("\n", " ")
        status = "OK" if item["ok"] else "FALLA"
        lines.append(f"| `{item['id']}` | {item['name']} | {status} | {detail} |")

    lines += [
        "",
        "## 2. Nodos de consenso",
        "",
        "| Nodo | Dirección | Altura | Pares | Protocolo |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for node in snapshot["nodes"]:
        lines.append(
            f"| {node['name']} | `{node['address']}` | {node['blocks']} | "
            f"{node['connections']} | {node['protocol_version']} |"
        )

    lines += [
        "",
        "## 3. Wallets externas",
        "",
        "| Wallet | Dirección | Saldo RGH | UI |",
        "| --- | --- | ---: | --- |",
    ]
    for wallet in snapshot["wallets"]:
        lines.append(
            f"| {wallet['name']} | `{wallet['address']}` | {wallet['balance']} | {wallet['web']} |"
        )

    asset = snapshot.get("asset") or {}
    lines += [
        "",
        "## 4. Activo RGH",
        "",
        f"- Nombre: **{asset.get('name', 'RGH')}**",
        f"- Suministro: **{asset.get('issueqty', 0)}**",
        f"- Unidades enteras (multiple): **{asset.get('multiple', 0)}**",
        f"- Reemisible: **{asset.get('open', False)}**",
        f"- Emisión txid: `{asset.get('issuetxid', '')}`",
        "",
        "## 5. Transferencia de demostración",
        "",
    ]
    demo = evidence["state"].get("demo") or {}
    if demo:
        lines += [
            f"- txid: `{demo.get('txid')}`",
            f"- Importe: **{demo.get('amount')} RGH**",
            f"- De: `{demo.get('from')}`",
            f"- A: `{demo.get('to')}`",
            f"- Bloque: **{demo.get('blockheight')}**",
            f"- Confirmaciones: **{demo.get('confirmations')}**",
        ]
    else:
        lines.append("Sin transferencia registrada.")

    lines += [
        "",
        "## 6. Parámetros de la cadena",
        "",
        "| Parámetro | Valor |",
        "| --- | --- |",
    ]
    for key, value in snapshot["chain"]["params"].items():
        lines.append(f"| `{key}` | `{value}` |")

    lines += [
        "",
        "## 7. Artefactos y huellas SHA-256",
        "",
        "| Archivo | Bytes | SHA-256 |",
        "| --- | ---: | --- |",
    ]
    artifacts = next(
        (item["detail"] for item in evidence["assertions"] if item["id"] == "entrega.artefactos"),
        {},
    )
    if isinstance(artifacts, dict):
        for path, meta in artifacts.items():
            lines.append(f"| `{path}` | {meta['bytes']} | `{meta['sha256']}` |")

    lines += [
        "",
        "## 8. Reproducción",
        "",
        "```bash",
        "make reset      # elimina volúmenes y estado local",
        "make up         # construye imágenes, levanta 5 nodos + 2 wallets y emite RGH",
        "make demo       # transferencia real Alice → Bob",
        "make verify     # repite estas comprobaciones y regenera la evidencia",
        "```",
        "",
        "> Evidencia generada automáticamente por `scripts/verify.py`.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    sys.exit(main())
