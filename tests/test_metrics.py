import random, sys, unittest
sys.path.insert(0, "src")
from data import generate
from metrics import enrich, p_chart_limits, cusum_shift, scorecard, dual_source, late_rate_alerts, risk_score


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = enrich(generate())

    def test_p_chart_hand_check(self):
        lo, hi = p_chart_limits(0.1, 100)  # se = sqrt(.1*.9/100)=0.03
        self.assertAlmostEqual(hi, 0.19)
        self.assertAlmostEqual(lo, 0.01)

    def test_limits_clamped(self):
        lo, hi = p_chart_limits(0.01, 10)
        self.assertEqual(lo, 0.0)

    def test_cusum_detects_a_step(self):
        rng = random.Random(1)
        v = [rng.gauss(5, 1) for _ in range(12)] + [rng.gauss(8, 1) for _ in range(8)]
        i = cusum_shift(v)
        self.assertIsNotNone(i)
        self.assertGreaterEqual(i, 12)

    def test_cusum_quiet_on_stable_series(self):
        rng = random.Random(2)
        self.assertIsNone(cusum_shift([rng.gauss(5, 1) for _ in range(30)], k=0.75, h=5))

    def test_planted_degradation_is_found(self):
        card = {c["supplier"]: c for c in scorecard(self.rows)}
        self.assertIsNotNone(card["S3"]["drift_month"])
        self.assertGreater(card["S3"]["late_alerts"], 0)

    def test_no_false_alarm_on_stable_supplier(self):
        self.assertEqual(late_rate_alerts(self.rows, "S8"), [])

    def test_risk_ranking_puts_planted_problem_first(self):
        self.assertEqual(scorecard(self.rows)[0]["supplier"], "S3")

    def test_risk_increases_with_each_factor(self):
        base = risk_score(0.1, 0.1, 0.2)
        self.assertGreater(risk_score(0.2, 0.1, 0.2), base)
        self.assertGreater(risk_score(0.1, 0.2, 0.2), base)
        self.assertGreater(risk_score(0.1, 0.1, 0.4), base)

    def test_dual_source_arithmetic_and_category_guard(self):
        r = dual_source(self.rows, "S3", "S4", 0.5)
        n3 = len([x for x in self.rows if x["supplier"] == "S3"])
        self.assertAlmostEqual(r["orders_moved"], round(n3 * 0.5, 1))
        with self.assertRaises(ValueError):
            dual_source(self.rows, "S3", "S1", 0.5)

    def test_otif_requires_both(self):
        bad = [r for r in self.rows if r["on_time"] and r["fill"] < 0.95]
        self.assertTrue(all(r["otif"] == 0 for r in bad))

    def test_deterministic(self):
        self.assertEqual(generate(), generate())


if __name__ == "__main__":
    unittest.main()
