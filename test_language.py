import unittest

from detector import scan, credit_claim
from linked import compare


class ShopperLanguage(unittest.TestCase):
    payment = "upi://pay?pa=market@ybl&am=499&cu=INR"

    def test_safety_advice(self):
        for msg in (
            "OTP kabhi share mat karo",
            "UPI PIN kabhi bhi share nahi karna",
            "अपना ओटीपी कभी साझा न करें",
            "Paise paane ke liye QR scan mat karo",
            "पैसे प्राप्त करने के लिए क्यूआर कोड स्कैन न करें",
        ):
            with self.subTest(msg=msg):
                self.assertNotEqual(scan(msg)["level"], "High risk")

    def test_requests_after_advice(self):
        for msg in (
            "OTP kabhi share mat karo. Ab PIN bhejo.",
            "अपना ओटीपी कभी साझा न करें। अपना पिन भेजें।",
            "Paise paane ke liye QR scan mat karo. Share your OTP.",
            "पैसे प्राप्त करने के लिए क्यूआर कोड स्कैन न करें। ओटीपी भेजें।",
        ):
            with self.subTest(msg=msg):
                self.assertEqual(scan(msg)["level"], "High risk")

    def test_incoming_qr(self):
        for msg in (
            "Paise paane ke liye QR scan karo",
            "पैसे प्राप्त करने के लिए क्यूआर कोड स्कैन करें",
        ):
            with self.subTest(msg=msg):
                result = scan(msg)
                self.assertEqual(result["level"], "High risk")
                self.assertEqual(result["context"], "Digital payment")

    def test_refund_variants(self):
        for msg in (
            "₹499 ka paisa wapas milega",
            "आपको ₹499 वापस मिलेंगे",
            "आपको ₹499 का रिफ़ंड मिलेगा",
            "Refund of Rs. 499 not yet credited",
            "आपका रिफंड आ गया है। आपको ₹499 वापस मिलेंगे।",
        ):
            with self.subTest(msg=msg):
                self.assertTrue(compare([msg, self.payment])["flow"])

    def test_previous_amount_does_not_identify_the_next_credit(self):
        msg = "Refund of Rs. 100 credited. Your next refund is ready."
        self.assertTrue(credit_claim(msg))
        self.assertIsNone(compare([msg, self.payment])["flow"])

    def test_settled(self):
        for msg in (
            "Refund of Rs. 499 has been credited",
            "Refund of ₹499.00 has been credited",
            "आपका ₹499 का रिफंड आ गया है",
        ):
            with self.subTest(msg=msg):
                self.assertIsNone(compare([msg, self.payment])["flow"])
