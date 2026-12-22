import base64
import binascii
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from hushsplit import create_bill, is_valid_pay_address
from hushsplit.core import split_equal


def demo_pay_address():
    raw = bytes(range(131))
    crc = (binascii.crc32(raw) & 0xFFFFFFFF).to_bytes(4, "big")
    return base64.urlsafe_b64encode(raw + crc).decode().rstrip("=")


class TestPayAddress(unittest.TestCase):
    def test_valid(self):
        self.assertTrue(is_valid_pay_address(demo_pay_address()))

    def test_tampered_crc_rejected(self):
        addr = demo_pay_address()
        bad = addr[:-2] + ("AA" if not addr.endswith("AA") else "BB")
        self.assertFalse(is_valid_pay_address(bad))

    def test_garbage_rejected(self):
        self.assertFalse(is_valid_pay_address(""))
        self.assertFalse(is_valid_pay_address("0x1234"))
        self.assertFalse(is_valid_pay_address(None))


class TestSplit(unittest.TestCase):
    def test_equal_split_exact(self):
        self.assertEqual(split_equal(100, 3), [34, 33, 33])
        self.assertEqual(sum(split_equal(99991, 7)), 99991)


class TestBill(unittest.TestCase):
    def setUp(self):
        self.bill = create_bill(
            "Team dinner", "USDT", 9000, demo_pay_address(),
            ["alice", "bob", "carol"],
        )

    def test_invalid_pay_address_blocks_creation(self):
        with self.assertRaises(ValueError):
            create_bill("x", "USDT", 100, "not-an-address", ["a"])

    def test_shares_must_sum_to_total(self):
        with self.assertRaises(ValueError):
            create_bill("x", "USDT", 100, demo_pay_address(), ["a", "b"], [60, 30])

    def test_payment_flow_and_public_view_hides_people(self):
        self.bill.record_payment("alice", 3000)
        view = self.bill.public_view()
        self.assertEqual(view["progress_percent"], 33.3)
        self.assertEqual(view["paid_count"], 1)
        self.assertNotIn("alice", str(view))
        self.assertNotIn("3000", str(view))

    def test_wrong_amount_rejected(self):
        with self.assertRaises(ValueError):
            self.bill.record_payment("bob", 2999)

    def test_double_payment_rejected(self):
        self.bill.record_payment("bob", 3000)
        with self.assertRaises(ValueError):
            self.bill.record_payment("bob", 3000)

    def test_disclosure_requires_token(self):
        self.bill.record_payment("carol", 3000)
        with self.assertRaises(PermissionError):
            self.bill.disclosure_receipt("wrong")
        receipt = self.bill.disclosure_receipt(self.bill.reveal_token)
        paid = {p["pseudonym"]: p["paid"] for p in receipt["participants"]}
        self.assertEqual(paid, {"alice": False, "bob": False, "carol": True})

    def test_settled_when_all_paid(self):
        for name in ["alice", "bob", "carol"]:
            self.bill.record_payment(name, 3000)
        self.assertTrue(self.bill.public_view()["settled"])


if __name__ == "__main__":
    unittest.main()
