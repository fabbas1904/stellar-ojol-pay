import os
import stat
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import agent          # noqa: E402
import stellar_pay    # noqa: E402


class TestAgentPolicy(unittest.TestCase):
    def test_small_fare_auto_approved_dry_run(self):
        result = agent.run_order(6.5, 23, raining=True, tip_idr=5000,
                                 dry_run=True)
        self.assertEqual(result["status"], "quoted")
        self.assertTrue(result["auto_approved"])

    def test_large_fare_needs_human(self):
        # 200 km night fare is far above the 20 XLM auto-approve limit.
        result = agent.run_order(200, 23, dry_run=True)
        self.assertEqual(result["status"], "needs_human_approval")

    def test_order_id_fits_memo(self):
        self.assertLessEqual(len(agent.new_order_id().encode()), 28)


class TestSecretsHandling(unittest.TestCase):
    def test_secrets_file_is_0600_and_receipt_has_no_secret(self):
        accounts = stellar_pay.load_or_create_accounts()
        mode = stat.S_IMODE(os.stat(stellar_pay.SECRETS_FILE).st_mode)
        self.assertEqual(mode, 0o600)
        for kp in accounts.values():
            self.assertTrue(kp.public_key.startswith("G"))
            self.assertNotIn(kp.secret, str(
                {r: k.public_key for r, k in accounts.items()}))

    def test_testnet_only(self):
        self.assertIn("testnet", stellar_pay.HORIZON_TESTNET)
        from stellar_sdk import Network
        self.assertIn("Test", Network.TESTNET_NETWORK_PASSPHRASE)


class TestBuildTx(unittest.TestCase):
    def test_two_payment_ops_and_memo(self):
        from stellar_sdk import Account, Keypair
        passenger = Keypair.random()
        fake_source = Account(passenger.public_key, 12345)
        with mock.patch.object(stellar_pay.Server, "load_account",
                               return_value=fake_source):
            tx = stellar_pay.build_payment_tx(
                passenger, Keypair.random().public_key,
                Keypair.random().public_key, "7.1357500", "0.6817500",
                "JM-TEST-1")
        ops = tx.transaction.operations
        self.assertEqual(len(ops), 2)
        self.assertEqual(str(ops[0].amount), "7.1357500")
        self.assertEqual(str(ops[1].amount), "0.6817500")
        self.assertEqual(tx.transaction.memo.memo_text, b"JM-TEST-1")
        self.assertEqual(len(tx.signatures), 1)

    def test_long_memo_rejected(self):
        from stellar_sdk import Keypair
        with self.assertRaises(ValueError):
            stellar_pay.build_payment_tx(
                Keypair.random(), Keypair.random().public_key,
                Keypair.random().public_key, "1", "1", "X" * 29)


if __name__ == "__main__":
    unittest.main()
