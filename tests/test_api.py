import unittest
from fastapi.testclient import TestClient
from api import app
from scoring import load_model, review

MODEL = load_model()
ROW = dict(consent=1, coverage="none", sessions=16, views=4, saved=1, days=3)


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health_and_no_ui(self):
        self.assertEqual(self.client.get("/health").json()["status"], "ok")
        for path in ["/", "/docs", "/redoc"]:
            self.assertEqual(self.client.get(path).status_code, 404)
        self.assertEqual(self.client.get("/openapi.json").status_code, 200)

    def test_opt_out(self):
        data = self.client.post(
            "/review", json={"consent": False, "description": "Bệnh viện"}
        ).json()
        self.assertIsNone(data["payment_probability"])
        self.assertIsNone(data["probability"])

    def test_prediction(self):
        data = self.client.post(
            "/review", json=dict(ROW, consent=True, description="QR Nhà thuốc")
        ).json()
        self.assertTrue(data["likely_healthcare"])
        self.assertAlmostEqual(data["probability"], review(MODEL, ROW)["probability"])

    def test_reject_bad_request(self):
        for row in [
            {},
            dict(ROW, consent="false"),
            dict(ROW, consent=True, days=91),
            dict(ROW, consent=True, extra="unexpected"),
            dict(consent=True, coverage="none"),
        ]:
            self.assertEqual(self.client.post("/review", json=row).status_code, 422)

    def history(self, **kwargs):
        record = dict(
            ROW,
            consent=True,
            as_of="2026-04-01",
            debits=[
                dict(reference=str(i), date_posted=d, description="QR Bệnh viện", vnd=1000)
                for i, d in enumerate(
                    ["2025-12-31", "2026-01-01", "2026-03-31", "2026-04-01", "2026-04-02"]
                )
            ],
        )
        return self.client.post("/review/history", json={**record, **kwargs})

    def test_history_boundaries(self):
        r = self.history().json()
        self.assertEqual(
            (r["reviewed_debits"], r["likely_payments"], r["estimated_vnd"]), (2, 2, 2000)
        )
        self.assertTrue(r["matches_scenario"])

    def test_history_consent(self):
        r = self.history(consent=False).json()
        self.assertEqual(r["action"], "blocked")
        for field in (
            "likely_payments",
            "reviewed_debits",
            "probability",
            "matches_scenario",
            "estimated_vnd",
        ):
            self.assertIsNone(r[field])

    def test_coverage_routes(self):
        for coverage in ("public", "private", "unknown", "employer"):
            r = self.history(coverage=coverage).json()
            self.assertFalse(r["matches_scenario"])
            if coverage != "public":
                self.assertIsNone(r["probability"])

    def test_empty_history(self):
        r = self.history(debits=[]).json()
        self.assertFalse(r["matches_scenario"])
        self.assertEqual(r["estimated_vnd"], 0)
        self.assertEqual(r["probability"], self.history().json()["probability"])

    def test_history_validation(self):
        d = dict(reference="r", vnd=5000, description="example", date_posted="2026-03-05")
        for debits in [[d, d], [dict(d, vnd=-1)], [dict(d, date_posted="bad")], [d] * 501]:
            self.assertEqual(self.history(debits=debits).status_code, 422)
        self.assertEqual(self.history(as_of="2026-02-30").status_code, 422)
