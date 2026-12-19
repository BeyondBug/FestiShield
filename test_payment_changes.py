import unittest
from linked import compare


class PaymentChanges(unittest.TestCase):
    first = "upi://pay?pa=market@ybl&am=450&pn=Market"

    def check_pair(self, second):
        return compare([self.first, "Your winter order", "upi://pay?" + second])

    def test_replacement(self):
        result = self.check_pair("pa=other@ybl&am=4500&pn=Market")
        self.assertEqual(result["level"], "High risk")
        self.assertEqual(result["findings"][0]["refs"], [1, 3])
        self.assertEqual(result["changes"], {"pa": True, "am": True})

    def test_equivalent_fields(self):
        result = self.check_pair("pa=MARKET@ybl&am=450.00")
        self.assertFalse(result["changes"])
        self.assertNotEqual(result["level"], "High risk")

    def test_price_only(self):
        result = self.check_pair("pa=market@ybl&am=460")
        self.assertEqual(result["changes"], {"pa": False, "am": True})
        self.assertEqual(result["level"], "Review carefully")

    def test_unspecified(self):
        result = self.check_pair("pa=market@ybl")
        self.assertTrue(result["changes"]["am"])
        self.assertNotEqual(result["level"], "High risk")

    def test_invalid_payment_excluded(self):
        result = self.check_pair("pa=invalid&am=4500")
        self.assertFalse(result["changes"])
        self.assertEqual(result["level"], "High risk")
