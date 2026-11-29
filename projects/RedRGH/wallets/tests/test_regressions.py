"""Regresiones de validación: ninguna entrada inválida debe enviar activos."""
import unittest
from decimal import Decimal
from rghwallet.cli import build_parser
from rghwallet.service import WalletError, WalletService
from test_service import FakeRPC, BOB

class AmountRegressionTests(unittest.TestCase):
    def setUp(self):
        self.rpc = FakeRPC()
        self.wallet = WalletService(rpc=self.rpc)

    def test_non_finite_values_rejected_before_rpc(self):
        for value in ('NaN', 'sNaN', 'Infinity', '-Infinity', float('nan'), float('inf')):
            with self.subTest(value=value):
                with self.assertRaises(WalletError):
                    self.wallet.send(BOB, value)
        self.assertEqual(self.rpc.calls, [])

    def test_huge_integer_returns_balance_error_not_decimal_crash(self):
        with self.assertRaisesRegex(WalletError, 'Saldo insuficiente'):
            self.wallet.send(BOB, '1e100')
        self.assertEqual(self.rpc.sent, [])

    def test_cli_preserves_fraction_instead_of_rounding_to_integer(self):
        args = build_parser().parse_args(['send', BOB, '1.00000000000000001'])
        self.assertEqual(args.amount, '1.00000000000000001')
        with self.assertRaises(WalletError):
            self.wallet.send(args.to, args.amount)
        self.assertEqual(self.rpc.sent, [])

    def test_exact_balance_can_be_sent(self):
        self.assertEqual(self.wallet.send(BOB, Decimal('1000000'))['amount'], '1000000')
        self.assertEqual(len(self.rpc.sent), 1)

    def test_invalid_values_do_not_send(self):
        for value in (None, True, False, '', 'abc', [], {}):
            with self.subTest(value=value):
                with self.assertRaises(WalletError):
                    self.wallet.send(BOB, value)
        self.assertEqual(self.rpc.sent, [])
