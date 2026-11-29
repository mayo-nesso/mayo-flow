import unittest

from boxoffice import money
from boxoffice.errors import BadRequest


class FeeTest(unittest.TestCase):
    def test_fee_is_a_percentage_rounded_up(self):
        self.assertEqual(money.fee_cents(10000), 750)
        self.assertEqual(money.fee_cents(1001), 76)
        self.assertEqual(money.fee_cents(1000), 75)

    def test_fee_has_a_minimum(self):
        self.assertEqual(money.fee_cents(0), 50)
        self.assertEqual(money.fee_cents(100), 50)

    def test_fee_never_rounds_down(self):
        for amount in range(0, 5000, 37):
            exact = amount * money.FEE_BPS / 10000
            self.assertGreaterEqual(money.fee_cents(amount), exact)

    def test_total_adds_the_fee(self):
        self.assertEqual(money.total_with_fee(10000), 10750)

    def test_other_rate(self):
        self.assertEqual(money.fee_cents(2000, bps=100), 50)
        self.assertEqual(money.fee_cents(20001, bps=100), 201)

    def test_amounts_must_be_whole_cents(self):
        for bad in (12.5, "100", -1, True, None):
            with self.assertRaises(BadRequest):
                money.require_cents(bad)

    def test_fee_rejects_fractions(self):
        with self.assertRaises(BadRequest):
            money.fee_cents(10.5)

    def test_display(self):
        self.assertEqual(money.display(0), "0.00")
        self.assertEqual(money.display(2505), "25.05")
        self.assertEqual(money.display(100), "1.00")


if __name__ == "__main__":
    unittest.main()
