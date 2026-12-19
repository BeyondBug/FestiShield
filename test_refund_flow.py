import unittest

from detector import scan
from linked import compare

QR = "upi://pay?pa=winter@ybl&pn=Winter%20Desk&am=499&cu=INR"
OTHER = "upi://pay?pa=cafe@ybl&pn=Cafe&am=85&cu=INR"
FRESH = "Your ₹499 winter return will be credited as a refund tomorrow."


class RefundFlow(unittest.TestCase):
    def test_pending(self):
        for msg in ["Your winter refund of ₹499 is ready.", FRESH,
                    "A refund of ₹499 will be credited tomorrow.",
                    "Your ₹499 refund is yet to be processed.",
                    "Your refund of ₹499 should be credited within a week."]:
            with self.subTest(msg=msg):
                result = compare([msg, QR])
                self.assertEqual(result["level"], "High risk")
                self.assertEqual(result["flow"]["promised"], "499")
                self.assertEqual(scan(msg + " " + QR)["level"], "High risk")

    def test_receipts(self):
        for msg in ["You have received a refund of ₹499.",
                    "We credited your ₹499 refund yesterday.",
                    "Refund of ₹499.00 was credited today.",
                    "Your refund has already been processed.",
                    "Your ₹499 refund was credited and will appear on your next statement.",
                    "The ₹499 refund is complete.", "See our refund policy."]:
            with self.subTest(msg=msg):
                result = compare([msg, QR])
                self.assertIsNone(result["flow"])
                self.assertNotEqual(result["level"], "High risk")

    def test_shared_never(self):
        for msg in ["Never scan a QR code or enter your UPI PIN to receive a refund.",
                    "Never share your OTP or enter your PIN for a refund.",
                    "Never scan QR or share OTP to receive money.",
                    "Never enter your PIN or scan a QR to get cashback.",
                    "Never scan a QR, share your OTP or enter a PIN to receive money."]:
            with self.subTest(msg=msg):
                self.assertNotEqual(scan(msg)["level"], "High risk")
                self.assertIsNone(compare([msg, QR])["flow"])
        for msg in ["Never share your OTP. Enter your PIN now.",
                    "Never share your OTP, send your PIN now."]:
            self.assertEqual(scan(msg)["level"], "High risk")

    def test_unrelated(self):
        result = compare(["Winter refund ₹499 pending", OTHER])
        self.assertIsNone(result["flow"])
        self.assertEqual(result["level"], "Review carefully")
        self.assertIsNone(compare(["Refund ₹499 to shop@ybl", QR])["flow"])
        for msg, request in [
            ("Your refund is pending", OTHER),
            ("Your refund of ₹499 is pending", QR + "&tn=Invoice%204"),
            ("Your refund of ₹499 is pending", "upi://pay?pa=shop@ybl"),
        ]:
            self.assertIsNone(compare([msg, request])["flow"])

    def test_multiple_requests(self):
        r = compare(["Refund ₹499 pending", OTHER, QR])
        self.assertEqual(r["flow"]["outgoing"], 3)
        self.assertEqual(r["findings"][0]["refs"], [1, 3])
        self.assertEqual(r["flow"]["requested"], "499")
        for msg in ["Refund is ready", "Refund ₹499 is ready"]:
            r = compare([msg, QR, QR.replace("winter@", "another@")])
            self.assertIsNone(r["flow"])
            self.assertEqual(r["level"], "Review carefully")
        self.assertIsNone(compare(["Refund ₹499", "Cashback ₹499", QR])["flow"])

    def test_unrelated_requests(self):
        self.assertEqual(compare([QR, OTHER])["level"], "Review carefully")
