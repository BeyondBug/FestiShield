import unittest
from benchmark import evaluate, key


class EvaluationTests(unittest.TestCase):
    def test_exclusions_and_aggregates(self):
        seen = {key("Training 23")}
        rows = [
            ("ham", " training 12 "),
            ("ham", "Message 1"),
            ("ham", "Message 2"),
            ("ham", "Conflict"),
            ("smish", "conflict"),
            ("smish", "Other", "English"),
            ("ham", ""),
        ]
        result = evaluate(rows, seen, lambda _: {"level": "Review carefully"})
        self.assertEqual(result["counts"]["tested"], 2)
        self.assertEqual(result["counts"]["overlap"], 1)
        self.assertEqual(result["counts"]["conflicting_groups"], 1)
        self.assertEqual(result["counts"]["repeats"], 2)
        self.assertEqual(result["counts"]["invalid"], 1)
        self.assertEqual(result["by_language"]["English/smish"]["Review carefully"], 1)
        self.assertNotIn("Message", str(result))
        self.assertEqual(evaluate(rows[:-1], seen)["counts"]["overlap"], 6)
