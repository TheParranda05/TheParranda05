"""Pruebas unitarias del software de wallet (sin red).

Se ejecutan con:
    PYTHONPATH=wallets python3 -m unittest discover -s wallets/tests -v
"""

import unittest
from decimal import Decimal

from rghwallet.rpc import RPCError
from rghwallet.service import WalletError, WalletService

ALICE = "1N4f1vHJnAK9Srio5EKjRGp87RjdWkmEsFpmYM"
BOB = "1CpCF6yp44GXEojJot7UqpPe7TcYnq7SBSVrmc"


class FakeRPC:
    def __init__(self):
        self.calls = []
        self.balance = 1000000
        self.asset_issue_txid = "issue-txid"
        self.sent = []
        self.txs = [
            {
                "txid": "issue-txid",
                "addresses": {ALICE: 1000000},
                "confirmations": 10,
                "blockheight": 1,
                "time": 100,
            },
            {
                "txid": "tx-out",
                "addresses": {BOB: 250000, ALICE: -250000},
                "confirmations": 3,
                "blockheight": 9,
                "time": 200,
                "comment": "demo",
                "to": "Bob",
            },
            {
                "txid": "ajena",
                "addresses": {BOB: 1, "1OtroDestino": -1},
                "confirmations": 1,
                "blockheight": 10,
                "time": 300,
            },
        ]

    def call(self, method, *params):
        self.calls.append((method, params))
        if method == "getaddresses":
            return [ALICE]
        if method == "gettotalbalances":
            return [{"name": "RGH", "qty": self.balance}]
        if method == "getbalance":
            return 0
        if method == "listassets":
            return [{
                "name": "RGH",
                "issueqty": 1000000,
                "issuetxid": self.asset_issue_txid,
                "multiple": 1,
                "open": False,
            }]
        if method == "getinfo":
            return {
                "chainname": "rghchain",
                "description": "Red RGH",
                "blocks": 10,
                "connections": 6,
                "protocolversion": 20013,
                "miningpaused": False,
            }
        if method == "getblockchainparams":
            return {"target-block-time": 5, "chain-description": "Red RGH"}
        if method == "getpeerinfo":
            return [{"addr": "172.24.0.2:8571", "synced_blocks": 10, "subver": "/MultiChain/"}]
        if method == "validateaddress":
            return {"isvalid": params[0] in (ALICE, BOB)}
        if method == "sendasset":
            self.sent.append(params)
            return "sent-txid"
        if method == "subscribe":
            return True
        if method == "listassettransactions":
            return self.txs
        if method == "signmessage":
            return "firma-base64"
        if method == "verifymessage":
            return True
        raise RPCError(-32601, "método no simulado: {}".format(method))


class WalletServiceTests(unittest.TestCase):
    def setUp(self):
        self.rpc = FakeRPC()
        self.wallet = WalletService(
            rpc=self.rpc, wallet_id="alice", wallet_name="Alice", asset="RGH"
        )

    def test_address(self):
        self.assertEqual(self.wallet.address(), ALICE)

    def test_overview(self):
        data = self.wallet.overview()
        self.assertEqual(data["wallet"]["address"], ALICE)
        self.assertEqual(data["balance"]["asset"], "1000000")
        self.assertEqual(data["asset"]["supply"], 1000000)
        self.assertTrue(data["chain"]["synced"])

    def test_send_happy_path(self):
        result = self.wallet.send(BOB, 250000, "demo")
        self.assertEqual(result["txid"], "sent-txid")
        self.assertEqual(result["amount"], "250000")
        self.assertEqual(self.rpc.sent[0][:4], (BOB, "RGH", 250000, 0))

    def test_send_rejects_fraction(self):
        with self.assertRaises(WalletError):
            self.wallet.send(BOB, 0.5)

    def test_send_rejects_zero_and_negative(self):
        for amount in (0, -1):
            with self.assertRaises(WalletError):
                self.wallet.send(BOB, amount)

    def test_send_rejects_insufficient_balance(self):
        with self.assertRaises(WalletError):
            self.wallet.send(BOB, 1000001)

    def test_send_rejects_invalid_address(self):
        with self.assertRaises(WalletError):
            self.wallet.send("direccion-invalida", 1)

    def test_send_rejects_self(self):
        with self.assertRaises(WalletError):
            self.wallet.send(ALICE, 1)

    def test_history_maps_directions_and_filters(self):
        history = self.wallet.history(limit=10)
        self.assertEqual([item["txid"] for item in history], ["tx-out", "issue-txid"])
        outgoing = history[0]
        self.assertEqual(outgoing["direction"], "out")
        self.assertEqual(outgoing["amount"], "250000")
        self.assertEqual(outgoing["counterparty"], [BOB])
        self.assertEqual(outgoing["comment"], "demo")
        issue = history[1]
        self.assertEqual(issue["category"], "issue")
        self.assertEqual(issue["direction"], "in")

    def test_sign_and_verify(self):
        signed = self.wallet.sign_message("hola")
        self.assertEqual(signed["signature"], "firma-base64")
        result = self.wallet.verify_message(ALICE, signed["signature"], "hola")
        self.assertTrue(result["valid"])

    def test_send_normalizes_amount(self):
        result = self.wallet.send(BOB, Decimal("1000.0"))
        self.assertEqual(result["amount"], "1000")


if __name__ == "__main__":
    unittest.main()
