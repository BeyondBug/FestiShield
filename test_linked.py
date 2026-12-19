import unittest
from detector import handler
from linked import compare

QR = "upi://pay?pa=winter@ybl&pn=Winter%20Desk&am=499&cu=INR"


class LinkedChecks(unittest.TestCase):
    def test_pair_reveals_conflict(self):
        for text in [
            "Your winter refund of ₹499 is ready.",
            "रिफंड के ₹499 तैयार हैं।",
            "Rs 499 cashback milega",
        ]:
            r = compare([text, QR])
            self.assertEqual(r["level"], "High risk")
            self.assertEqual(r["findings"][0]["refs"], [1, 2])
            self.assertNotIn("High risk", [i["level"] for i in r["items"]])

    def test_ordinary_shared_destination_does_not_prove_fraud(self):
        r = compare(["See https://shop.example/gifts", "https://shop.example/status"])
        self.assertEqual(r["level"], "Review carefully")
        self.assertEqual(
            r["groups"], [dict(kind="Link host", value="shop.example", refs=[1, 2])]
        )

    def test_comparison(self):
        r = compare([QR, "Rs 50 for supplies at other@ybl"])
        self.assertEqual(len(r["findings"]), 2)
        self.assertEqual(compare([QR, "Rs 499.00 for supplies"])["findings"], [])

    def test_written_prices_and_bank_handles(self):
        for text in ["450 rupees at shop@hdfcbank", "450 रुपये shop@sbi"]:
            findings = compare([text, QR])["findings"]
            self.assertEqual([f["title"] for f in findings],
                             ["Different amounts", "Different UPI recipients"])
        self.assertFalse(compare(["499 rupees. Contact shop@sbi.example", QR])["findings"])

    def test_no_escalation_from_duplicates(self):
        self.assertEqual(
            compare(["Happy Christmas at home"] * 2)["level"], "Few indicators"
        )

    def test_boundaries(self):
        for payload in ["string", [" "], ["ok", 1], ["a"] * 6, ["a", "b" * 4000]]:
            self.assertIn("error", handler({"messages": payload}, None))
