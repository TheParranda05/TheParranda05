"""HTTP validation with a fake RPC backend; no blockchain or funds required."""
import unittest
try:
    from fastapi.testclient import TestClient
    from rghwallet import web
except ImportError:
    TestClient = None
from rghwallet.service import WalletService
from test_service import FakeRPC, BOB

@unittest.skipIf(TestClient is None, 'Install wallets/requirements-dev.txt for API tests')
class APITests(unittest.TestCase):
    def setUp(self):
        self.rpc = FakeRPC()
        self.previous = web._service
        web._service = WalletService(rpc=self.rpc)
        self.client = TestClient(web.app)

    def tearDown(self):
        web._service = self.previous
        self.client.close()

    def test_send_valid(self):
        response = self.client.post('/api/send', json={'to': BOB, 'amount': '1000'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['amount'], '1000')
        self.assertEqual(len(self.rpc.sent), 1)

    def test_non_finite_and_invalid_amounts_are_client_errors(self):
        for value in ('NaN', 'Infinity', '-Infinity', 'abc', None, True, -1, 0, '1e100'):
            with self.subTest(value=value):
                response = self.client.post('/api/send', json={'to': BOB, 'amount': value})
                self.assertIn(response.status_code, (400, 422))
        self.assertEqual(self.rpc.sent, [])

    def test_precise_fraction_rejected(self):
        response = self.client.post('/api/send', json={'to': BOB, 'amount': '1.00000000000000001'})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.rpc.sent, [])

    def test_backup_denied_without_token(self):
        self.assertEqual(self.client.get('/api/backup').status_code, 403)

    def test_overview_is_read_only(self):
        self.assertEqual(self.client.get('/api/overview').status_code, 200)
        self.assertEqual(self.rpc.sent, [])
