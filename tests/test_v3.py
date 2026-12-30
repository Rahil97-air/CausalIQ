import unittest, tempfile, json, httpx
from unittest.mock import patch
from fastapi.testclient import TestClient
import app, agent, provider
from modeling import comparison, design
from parameters import extract
from live_check import CASES

P = dict(budget=1000, cost=0.05, margin=0.4)
Q = "I am a marketing manager planning my next campaign. Analyse which campaign performed better, whether the improvement was statistically significant, whether it is profitable under the current budget, and which customer targeting strategy I should consider. Provide a recommendation based on the available evidence."


class Version3(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        app.DB = tmp.name + "/runs.sqlite"
        self.client = TestClient(app.api)

    def post(self, q, **opts):
        return self.client.post("/api/ask", json={"question": q, **opts})

    def test_args(self):
        v, changes = extract(
            "Is it profitable with a $1,000 budget, $0.10 per email, 35% margin and 70% reach?",
            P,
        )
        self.assertEqual(v, dict(budget=1000, cost=0.1, margin=0.35))
        self.assertEqual(changes["reach"], 70)
        self.assertEqual(self.post("Budget $400 and budget $200").status_code, 422)
        self.assertEqual(self.post("Compare targeting at 43% reach").status_code, 422)
        self.assertEqual(
            self.post("Is it profitable at $0 per email?").status_code, 422
        )

    def test_turns(self):
        run = self.post("Profit with a $700 budget and $1 per email?").json()
        self.assertIn("−$484.45", run["answer"])
        for _ in range(5):
            run = self.post("Reduce the budget by 30%", parent=run["id"]).json()
        self.assertEqual(len(run["context"]["recent"]), 4)
        self.assertAlmostEqual(run["inputs"]["budget"], 117.65)

    @patch.dict("os.environ", GROQ_API_KEY="mock")
    def test_completed_sensitivity_removed_from_queue(self):
        with patch("agent.remote", return_value=("scenario", 15)):
            r = self.post("Profit at $700 budget, $0.05 per email and 40% margin?", online=True).json()
        self.assertIn("sensitivity", r["evidence"])
        self.assertEqual(r["pending"], [])
        self.assertTrue(r["verified"])
        self.assertEqual(self.client.get("/api/runs").json()[0]["pending"], [])

    def test_html(self):
        r = self.post("How many buyers? <script>alert(0)</script>").json()
        page = self.client.get("/api/report/" + r["id"])
        self.assertIn("&lt;script&gt;", page.text)
        self.assertNotIn("<script>", page.text)

    def test_models(self):
        for sample in comparison():
            self.assertEqual(len(sample["models"]), 5)
            for m in sample["models"]:
                self.assertAlmostEqual(m["points"][-1], sample["full"])
                self.assertAlmostEqual(m["auuc"] - sample["full"] / 2, m["qini"])
                self.assertLessEqual(m["ci"][0], m["ci"][1])
                if m["name"] == "Purchase":
                    self.assertEqual(m["paired"], [0.0, 0.0])

    def test_shared_estimates(self):
        for dashboard, model in zip(app.report()["policies"], comparison()):
            for row in dashboard["rows"]:
                for idx, label in [(0, "Uplift"), (1, "Purchase")]:
                    self.assertAlmostEqual(
                        row[label], model["models"][idx]["points"][row["pct"] // 5]
                    )

    def test_planning(self):
        n = design(0.57, 0.3, 80, 3, 20000)["per_arm"]
        self.assertGreater(n, design(0.57, 0.3, 80, 1, 20000)["per_arm"])
        self.assertGreaterEqual(design(0.57, 0.3, 80, 3, n)["power"], 0.8)

    def test_cases(self):
        for q, needs in CASES:
            with self.subTest(q=q):
                r = self.post(q).json()
                self.assertTrue(needs <= set(r["evidence"]))
                self.assertTrue(r["verified"])

    @patch.dict("os.environ", GROQ_API_KEY="mock")
    def test_complete(self):
        with patch("agent.remote", side_effect=[("targeting", 15), ("scenario", 16)]):
            r = self.post(Q, online=True).json()
            self.assertEqual(r["calls"], 2)
            self.assertEqual(
                set(r["evidence"]),
                {"quality", "experiment", "scenario", "sensitivity", "targeting"},
            )

    @patch.dict("os.environ", GROQ_API_KEY="mock")
    def test_throttling(self):
        resp = httpx.Response(
            429,
            request=httpx.Request("POST", "https://example.com"),
            headers={"Retry-After": "0"},
        )
        with patch(
            "agent.remote",
            side_effect=[
                httpx.HTTPStatusError("limit", request=resp.request, response=resp),
                ("experiment", 51),
            ],
        ):
            r = self.post(
                "Which campaign improved conversion significantly?", online=True
            ).json()
            self.assertEqual(r["calls"], 2)
            self.assertEqual(r["mode"], "Groq")
            self.assertEqual(len(r["attempts"]), 1)

    def test_wrong_number(self):
        with patch("agent.analyze", side_effect=["wrong output", "corrected"]):
            r = self.post("Conversion rates").json()
        self.assertFalse(r["verified"])
        self.assertEqual(
            self.client.post("/api/review/" + r["id"] + "/Approved").status_code, 409
        )

    @patch.dict("os.environ", GROQ_API_KEY="mock")
    def test_gloss(self):
        resp = httpx.Response(
            200,
            request=httpx.Request("POST", "https://example.com"),
            json={
                "usage": {"total_tokens": 17},
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "source": "Group metrics",
                                    "interpretation": "Profit was $1000000",
                                }
                            )
                        }
                    }
                ],
            },
        )
        with patch("agent.remote", return_value=("summary", 15)), patch(
            "agent.httpx.post", return_value=resp
        ):
            r = self.post("Conversion rates", online=True, explain=True).json()
            self.assertNotIn("1000000", r["answer"])
            self.assertTrue(r["warning"])
