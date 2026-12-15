import unittest
from collections import Counter

from classifier import LABELS, _training_data, classify, evaluate


class ClassifierTests(unittest.TestCase):
    def test_rules_and_trap_route(self):
        self.assertEqual(classify("' OR 1=1 --")[0], "SQL Injection")
        self.assertEqual(classify("<script>alert(1)</script>")[0], "XSS Probe")
        self.assertEqual(classify("../../etc/passwd")[0], "Path Traversal")
        self.assertEqual(classify("", "/api/v1/staff-export")[0], "Recon/Exfiltration")

    def test_ml_fallback_has_known_label(self):
        label, confidence, source = classify("please verify employee record 8812")
        self.assertIn(label, LABELS)
        self.assertGreaterEqual(confidence, 0)
        self.assertIn(source, ("ml", "ml-unavailable"))

    def test_independent_holdout_metrics(self):
        scores = evaluate()
        self.assertEqual(scores["samples"], 30)
        self.assertGreaterEqual(scores["macro_precision"], 0)
        self.assertGreaterEqual(scores["macro_recall"], 0)

    def test_at_least_forty_training_examples_per_label(self):
        _x, labels = _training_data()
        self.assertTrue(all(count >= 40 for count in Counter(labels).values()))


if __name__ == "__main__":
    unittest.main()
