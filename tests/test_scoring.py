import unittest
import math
from scoring import load_model, review, payment_probability

MODEL = load_model()
ROW = dict(consent=1, coverage="none", sessions=16, views=4, saved=1, days=3)


class ReviewTests(unittest.TestCase):
    def test_consent_first(self):
        for value in (0, None, "true", "0", -1):
            self.assertEqual(review(MODEL, dict(ROW, consent=value))["action"], "blocked")
            self.assertIsNone(review(MODEL, dict(ROW, consent=value))["probability"])

    def test_coverage(self):
        for value, action in [
            ("public", "supplement"),
            ("none", "compare"),
            ("private", "covered"),
            ("employer", "covered"),
            ("unknown", "confirm"),
            ("", "confirm"),
        ]:
            result = review(MODEL, dict(ROW, coverage=value))
            self.assertEqual(result["action"], action)
            self.assertEqual(result["probability"] is None, action in ("confirm", "covered"))

    def test_independent_of_spend(self):
        self.assertEqual(
            review(MODEL, ROW), review(MODEL, dict(ROW, spend=50000000, matches=50))
        )

    def test_explanation(self):
        r = review(MODEL, ROW)
        self.assertAlmostEqual(
            r["probability"],
            1 / (1 + math.exp(-MODEL["interest"]["bias"] - sum(r["contributions"]))),
        )

    def test_vietnamese(self):
        a = payment_probability(MODEL, "QR Bệnh viện Mây Vàng")
        b = payment_probability(MODEL, "QR BENH VIEN MAY VANG")
        self.assertAlmostEqual(a, b)
        self.assertGreater(a, MODEL["payment"]["threshold"])
        self.assertLess(
            payment_probability(MODEL, "POS Nhà sách"), MODEL["payment"]["threshold"]
        )

    def test_validation(self):
        with self.assertRaises(ValueError):
            review(MODEL, dict(ROW, views=-2))
