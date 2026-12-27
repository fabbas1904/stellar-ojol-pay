import sys
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from fare import quote, is_night  # noqa: E402


class TestFare(unittest.TestCase):
    def test_night_shift_window(self):
        self.assertTrue(is_night(23))
        self.assertTrue(is_night(0))
        self.assertTrue(is_night(4))
        self.assertFalse(is_night(5))
        self.assertFalse(is_night(12))

    def test_demo_order_math(self):
        # 6.5 km, 23:00, rain, IDR 5,000 tip, demo rate 5,000 IDR/XLM.
        q = quote(6.5, 23, raining=True, tip_idr=5000)
        self.assertEqual(q.fare_idr, "34087.5")
        self.assertEqual(q.gross_idr, "39087.5")
        self.assertEqual(q.gross_xlm, "7.8175000")
        self.assertEqual(q.platform_fee_xlm, "0.6817500")
        self.assertEqual(q.driver_xlm, "7.1357500")

    def test_split_sums_to_gross(self):
        for km, hour, rain, tip in [(1, 12, False, 0), (3.3, 23, True, 2500),
                                    (12.7, 2, False, 10000),
                                    (0.8, 18, True, 0)]:
            q = quote(km, hour, rain, tip)
            self.assertEqual(Decimal(q.driver_xlm)
                             + Decimal(q.platform_fee_xlm),
                             Decimal(q.gross_xlm))

    def test_tip_goes_fully_to_driver(self):
        no_tip = quote(5, 12, tip_idr=0)
        with_tip = quote(5, 12, tip_idr=5000)
        self.assertEqual(no_tip.platform_fee_xlm, with_tip.platform_fee_xlm)
        self.assertEqual(Decimal(with_tip.driver_xlm)
                         - Decimal(no_tip.driver_xlm), Decimal("1"))

    def test_minimum_fare(self):
        q = quote(0.5, 12)
        self.assertEqual(q.fare_idr, "12000")

    def test_day_no_surcharge(self):
        q = quote(4, 12)
        self.assertEqual(q.night_surcharge_idr, "0")
        self.assertEqual(q.rain_surcharge_idr, "0")

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            quote(0, 12)
        with self.assertRaises(ValueError):
            quote(5, 24)
        with self.assertRaises(ValueError):
            quote(5, 12, tip_idr=-1)


if __name__ == "__main__":
    unittest.main()
