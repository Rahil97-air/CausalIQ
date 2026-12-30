import unittest, tempfile
from unittest.mock import patch
import pandas as pd
from fastapi.testclient import TestClient
import app
from analytics_engine import report, simulate, validate, FILE
from agent import ask
import httpx


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = report()
        cls.tmp = tempfile.TemporaryDirectory()
        app.DB = cls.tmp.name + "/runs.db"
        cls.client = TestClient(app.api)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_experiment(self):
        self.assertEqual(
            [(x["n"], x["buyers"]) for x in self.d["arms"]],
            [(21306, 122), (21307, 267), (21387, 189)],
        )
        self.assertAlmostEqual(self.d["tests"][0]["delta"], 267 / 21307 - 122 / 21306)
        self.assertAlmostEqual(self.d["tests"][1]["delta"], 189 / 21387 - 122 / 21306)
        self.assertAlmostEqual(self.d["tests"][2]["delta"], 267 / 21307 - 189 / 21387)
        for x in self.d["tests"]:
            self.assertTrue(0 < x["lo"] < x["delta"] < x["hi"])
            self.assertLess(x["p"], 0.001)

    def test_invalid_data(self):
        d = pd.read_csv(FILE)
        with self.assertRaises(ValueError):
            validate(d.drop(columns=["spend"]))
        with self.assertRaises(ValueError):
            validate(d.iloc[:10].assign(segment="No E-Mail"))
        with self.assertRaises(ValueError):
            validate(d.assign(conversion=2))
        with self.assertRaises(ValueError):
            validate(d.assign(spend=-1))

    def test_policy(self):
        for p in self.d["policies"]:
            last = p["rows"][-1]
            for k in ["Purchase", "Uplift"]:
                self.assertAlmostEqual(last[k], last["Random"])

    def test_spend(self):
        d = pd.read_csv(FILE).groupby("segment").spend.mean()
        a = simulate(700, 0.05, 0.4)[0]
        self.assertEqual(a["contacts"], 14000)
        self.assertAlmostEqual(
            a["net"], 14000 * (d["Mens E-Mail"] - d["No E-Mail"]) * 0.4 - 700
        )
        self.assertEqual(simulate(0, 0.1, 0.4)[0]["net"], 0)
        self.assertEqual(simulate(999999, 0.01, 0.3)[0]["contacts"], 64000)

    def test_adaptation(self):
        for cost, needed in [(0.05, True), (5, False)]:
            result = ask("Profit?", dict(budget=1000, cost=cost, margin=0.4))
            self.assertEqual("sensitivity" in result["evidence"], needed)

    def test_api_bounds(self):
        for body in [{"margin": 1.01}, {"cost": 0}, {"budget": -1}, {"cost": 0.001}]:
            self.assertEqual(
                self.client.post("/api/simulate", json=body).status_code, 422
            )

    def test_persistence(self):
        r = self.client.post("/api/ask", json={"question": "Compare campaigns"}).json()
        path = "/api/review/" + r["id"] + "/Approved"
        self.assertEqual(self.client.post(path).status_code, 200)
        self.assertEqual(self.client.post(path).status_code, 409)
        self.assertEqual(self.client.get("/api/runs").json()[0]["status"], "Approved")

    def test_mocked_tool_call(self):
        def fake(*args, **kwargs):
            names = kwargs["json"]["response_format"]["json_schema"]["schema"][
                "properties"
            ]["action"]["enum"]
            choice = "summary" if "summary" in names else "finish"
            return httpx.Response(
                200,
                request=httpx.Request("POST", "https://example.com"),
                json={
                    "choices": [
                        {
                            "message": {
                                "content": __import__("json").dumps({"action": choice})
                            }
                        }
                    ],
                    "usage": {"total_tokens": 25},
                },
            )

        with patch.dict("os.environ", GROQ_MODEL="mock", GROQ_API_KEY="mock"), patch(
            "agent.httpx.post", side_effect=fake
        ):
            r = ask("Give me a report", {}, True)
            self.assertEqual(r["tokens"], 50)
            self.assertIn("267 buyers", r["answer"])


if __name__ == "__main__":
    unittest.main()
