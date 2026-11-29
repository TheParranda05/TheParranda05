"""Lógica de negocio de la wallet RGH.

Toda la interacción con la cadena pasa por JSON-RPC contra el demonio
MultiChain local del contenedor de la wallet. Las claves privadas nunca salen
del datadir de la wallet ni se exponen por la API.
"""

import hashlib
import os
import time
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .rpc import MultiChainRPC, RPCError

ADDRESS_MIN_LEN = 26
ADDRESS_MAX_LEN = 64


class WalletError(Exception):
    """Error de validación o de negocio de la wallet."""


def _utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class WalletService:
    def __init__(self, rpc=None, wallet_id=None, wallet_name=None, asset=None):
        self.rpc = rpc or MultiChainRPC(
            host=os.environ.get("RPC_HOST", "127.0.0.1"),
            port=int(os.environ.get("RPC_PORT", "8570")),
            user=os.environ.get("RPC_USER", "rghrpc"),
            password=os.environ.get("RPC_PASSWORD", ""),
        )
        self.wallet_id = wallet_id or os.environ.get("WALLET_ID", "wallet")
        self.wallet_name = wallet_name or os.environ.get("WALLET_NAME", "RGH Wallet")
        self.asset = asset or os.environ.get("ASSET_NAME", "RGH")
        self._address = None
        self._subscribed = False

    # ------------------------------------------------------------------ base
    def address(self, refresh=False):
        if self._address is None or refresh:
            addresses = self.rpc.call("getaddresses") or []
            if not addresses:
                raise WalletError("La wallet no tiene direcciones")
            self._address = addresses[0]
        return self._address

    def balance(self):
        balances = self.rpc.call("gettotalbalances") or []
        for item in balances:
            if item.get("name") == self.asset:
                return Decimal(str(item.get("qty", 0)))
        return Decimal("0")

    def native_balance(self):
        try:
            return Decimal(str(self.rpc.call("getbalance") or 0))
        except RPCError:
            return Decimal("0")

    def asset_info(self):
        try:
            assets = self.rpc.call("listassets", self.asset) or []
        except RPCError as exc:
            if exc.code == -708:  # aún no se ha emitido el activo
                return None
            raise
        for item in assets:
            if item.get("name") == self.asset:
                return item
        return None

    # --------------------------------------------------------------- consulta
    def overview(self):
        info = self.rpc.call("getinfo") or {}
        params = self.rpc.call("getblockchainparams") or {}
        asset = self.asset_info() or {}
        peers = self.rpc.call("getpeerinfo") or []

        synced_blocks = [
            int(peer.get("synced_blocks", 0) or 0) for peer in peers
        ]
        best_height = max(synced_blocks + [int(info.get("blocks", 0))])
        height = int(info.get("blocks", 0))
        synced = bool(peers) and height >= best_height - 1

        peer_view = []
        for peer in sorted(peers, key=lambda item: item.get("addr", "")):
            peer_view.append(
                {
                    "addr": peer.get("addr", ""),
                    "subver": peer.get("subver", ""),
                    "synced_blocks": int(peer.get("synced_blocks", 0) or 0),
                    "inbound": bool(peer.get("inbound", False)),
                }
            )

        return {
            "wallet": {
                "id": self.wallet_id,
                "name": self.wallet_name,
                "address": self.address(),
                "role": "wallet externa",
            },
            "chain": {
                "name": info.get("chainname", params.get("chain-name", "")),
                "description": info.get("description", ""),
                "height": height,
                "connections": int(info.get("connections", 0)),
                "peers": len(peers),
                "synced": synced,
                "target_block_time": params.get("target-block-time"),
                "protocol_version": info.get("protocolversion"),
                "mining_paused": bool(info.get("miningpaused", False)),
            },
            "asset": {
                "name": self.asset,
                "supply": asset.get("issueqty", 0),
                "multiple": asset.get("multiple", 1),
                "issue_txid": asset.get("issuetxid"),
                "open": bool(asset.get("open", False)),
            },
            "balance": {
                "asset": str(self.balance()),
                "native": str(self.native_balance()),
                "symbol": self.asset,
            },
            "peers": peer_view,
            "timestamp": _utc_now(),
        }

    def history(self, limit=50):
        try:
            limit = max(1, min(int(limit), 200))
        except (TypeError, ValueError):
            limit = 50

        self._ensure_subscription()
        try:
            transactions = self.rpc.call(
                "listassettransactions", self.asset, False, limit
            ) or []
        except RPCError as exc:
            if exc.code == -703:
                self._ensure_subscription(force=True)
                transactions = self.rpc.call(
                    "listassettransactions", self.asset, False, limit
                ) or []
            else:
                raise

        asset = self.asset_info() or {}
        issue_txid = asset.get("issuetxid")
        own_address = self.address()
        result = []

        for tx in transactions:
            addresses = tx.get("addresses") or {}
            if own_address not in addresses:
                continue
            delta = Decimal(str(addresses.get(own_address, 0)))
            if delta == 0:
                continue
            counterparties = [addr for addr in addresses if addr != own_address]
            if delta > 0:
                direction = "in"
            else:
                direction = "out"
            category = "issue" if tx.get("txid") == issue_txid else direction
            result.append(
                {
                    "txid": tx.get("txid"),
                    "direction": direction,
                    "category": category,
                    "amount": str(abs(delta)),
                    "counterparty": counterparties,
                    "confirmations": int(tx.get("confirmations", 0) or 0),
                    "blockheight": tx.get("blockheight"),
                    "blockhash": tx.get("blockhash"),
                    "time": tx.get("time"),
                    "comment": tx.get("comment", ""),
                    "to": tx.get("to", ""),
                    "valid": bool(tx.get("valid", True)),
                }
            )

        result.sort(key=lambda item: (item.get("blockheight") or 0,
                                      item.get("time") or 0), reverse=True)
        return result

    def transaction(self, txid):
        tx = self.rpc.call("gettransaction", txid)
        return {
            "txid": tx.get("txid", txid),
            "confirmations": int(tx.get("confirmations", 0)),
            "blockhash": tx.get("blockhash"),
            "blockheight": tx.get("blockheight"),
            "time": tx.get("time"),
            "valid": bool(tx.get("valid", True)),
            "comment": tx.get("comment", ""),
        }

    def network(self):
        info = self.rpc.call("getinfo") or {}
        peers = self.rpc.call("getpeerinfo") or []
        return {
            "height": info.get("blocks"),
            "connections": info.get("connections"),
            "peers": peers,
        }

    # ---------------------------------------------------------------- envío
    def send(self, to, amount, comment=""):
        to = (to or "").strip()
        if not to or len(to) < ADDRESS_MIN_LEN or len(to) > ADDRESS_MAX_LEN:
            raise WalletError("Dirección de destino inválida")

        try:
            quantity = Decimal(str(amount))
        except (InvalidOperation, TypeError, ValueError):
            raise WalletError("Cantidad inválida")

        if not quantity.is_finite():
            raise WalletError("La cantidad debe ser un número finito")
        if quantity <= 0:
            raise WalletError("La cantidad debe ser mayor que cero")
        if quantity != quantity.to_integral_value():
            raise WalletError(
                "El activo RGH usa unidades enteras; no se admiten fracciones"
            )

        validation = self.rpc.call("validateaddress", to) or {}
        if not validation.get("isvalid"):
            raise WalletError("La dirección de destino no pertenece a la red RGH")

        if to == self.address():
            raise WalletError("No se puede enviar a la misma dirección de origen")

        available = self.balance()
        if quantity > available:
            raise WalletError(
                "Saldo insuficiente: disponible {} {}, solicitado {} {}".format(
                    available, self.asset, quantity, self.asset
                )
            )

        quantity = int(quantity)
        txid = self.rpc.call(
            "sendasset",
            to,
            self.asset,
            int(quantity),
            0,
            (comment or "").strip(),
            "",
        )
        return {
            "txid": txid,
            "to": to,
            "amount": str(quantity),
            "asset": self.asset,
            "comment": (comment or "").strip(),
            "submitted_at": _utc_now(),
        }

    def sign_message(self, message):
        if not message:
            raise WalletError("El mensaje no puede estar vacío")
        signature = self.rpc.call("signmessage", self.address(), message)
        return {
            "address": self.address(),
            "message": message,
            "signature": signature,
        }

    def verify_message(self, address, signature, message):
        if not address or not signature or not message:
            raise WalletError("Dirección, firma y mensaje son obligatorios")
        valid = self.rpc.call("verifymessage", address, signature, message)
        return {"valid": bool(valid), "address": address, "message": message}

    # -------------------------------------------------------------- respaldo
    def backup(self):
        backup_dir = Path("/data/backups")
        backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        target = backup_dir / "wallet-{}-{}.dat".format(self.wallet_id, stamp)
        self.rpc.call("backupwallet", str(target))
        if not target.exists():
            raise WalletError("El demonio no generó el respaldo")
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        return {
            "path": str(target),
            "filename": target.name,
            "size": target.stat().st_size,
            "sha256": digest,
        }

    # --------------------------------------------------------------- interno
    def _ensure_subscription(self, force=False):
        if self._subscribed and not force:
            return
        try:
            self.rpc.call("subscribe", self.asset)
        except RPCError as exc:
            # -708: ya suscrito a este activo
            if exc.code not in (-708,):
                raise
        self._subscribed = True


def service_from_env():
    return WalletService(
        wallet_id=os.environ.get("WALLET_ID", "wallet"),
        wallet_name=os.environ.get("WALLET_NAME", "RGH Wallet"),
        asset=os.environ.get("ASSET_NAME", "RGH"),
    )
