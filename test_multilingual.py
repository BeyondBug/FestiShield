import unittest
from detector import scan
from multilingual import lang_normalize


class MultilingualTests(unittest.TestCase):
    def test_routine_bengali(self):
        for text in ["আপনি কেমন আছেন", "শুভ নববর্ষ!", "আপনার ওটিপি পাঠাবেন না"]:
            self.assertEqual(scan(text)["level"], "Few indicators")

    def test_risky_actions(self):
        for text in [
            "আপনার ব্যাংক অ্যাকাউন্ট বন্ধ হবে, এখনই ক্লিক করুন https://bank.example",
            "আপনার ওটিপি পাঠান",
            "টাকা পেতে স্ক্যান করুন",
            "Claim your free gift at https://sample.example",
        ]:
            self.assertEqual(scan(text)["level"], "High risk")

    def test_generic_link_does_not_escalate(self):
        self.assertEqual(
            scan("Click here to view our opening hours https://library.example")["level"],
            "Review carefully",
        )

    def test_normalization(self):
        self.assertEqual(lang_normalize("Pay ২৫ at https://example.org/private"),
                         lang_normalize("pay 99 at https://other.example/path"))

    def test_model_support_only(self):
        for text in ["আপনি কেমন আছেন", "Your bank account will close", "Holiday gift"]:
            self.assertNotEqual(scan(text)["level"], "High risk")
        self.assertEqual(scan("🛍")["level"], "Review carefully")
