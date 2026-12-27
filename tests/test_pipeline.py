import csv
import json
import unittest
from scoring import BASE, review, route, load_model
from cohorts import load
from batch import demo

MODEL = load_model()


class PipelineTests(unittest.TestCase):
    def test_data_separation(self):
        c, tx, eligible = load()
        self.assertTrue(c.id.is_unique)
        self.assertTrue(tx.id.isin(c[c.consent.eq(1)].id).all())
        self.assertTrue(eligible.coverage.isin(["public", "none"]).all())
        self.assertTrue(c[c.split == "demo"].requested.isna().all())
        self.assertTrue((tx.date < tx.as_of).all())
        self.assertEqual(
            list(c.sort_values("as_of").split.unique()),
            ["train", "validation", "test", "demo"],
        )

    def test_export(self):
        customers, _, _ = load()
        profiles = customers[customers.split == "demo"].set_index("id").to_dict("index")
        with (BASE / "reports/demo_predictions.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(set(profiles), {r["id"] for r in rows})
        for r in rows:
            profile = profiles[r["id"]]
            self.assertEqual(route(profile), r["action"])
            if not profile["consent"]:
                self.assertFalse(
                    r["estimated_vnd"] or r["likely_payments"] or r["probability"]
                )
            if r["probability"]:
                self.assertAlmostEqual(
                    float(r["probability"]), review(MODEL, profile)["probability"], places=5
                )

    def test_metrics(self):
        for m in json.loads((BASE / "reports/metrics.json").read_text()).values():
            self.assertEqual(m["tp"] + m["tn"] + m["fp"] + m["fn"], m["test"])
            self.assertAlmostEqual(m["recall"], m["tp"] / (m["tp"] + m["fn"]))
            self.assertAlmostEqual(m["precision"], m["tp"] / (m["tp"] + m["fp"]))

    def test_scenario(self):
        customers, tx, _ = load()
        report = demo(customers, tx, MODEL)
        matches = report[(report.action == "compare") & (report.likely_payments > 0)]
        self.assertEqual(len(matches), 111)
        self.assertFalse(report[report.action == "blocked"].estimated_vnd.notna().any())
        self.assertTrue(matches.estimated_vnd.gt(0).all())
