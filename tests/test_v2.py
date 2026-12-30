import unittest, os, tempfile
from unittest.mock import patch
import httpx
from fastapi.testclient import TestClient
import app, provider
from agent import ask
from analytics_engine import report

P = {"budget": 700, "cost": 1, "margin": 0.4}


class V2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        report()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.old = app.DB
        app.DB = self.tmp.name + "/test.sqlite"
        self.client = TestClient(app.api)

    def tearDown(self):
        app.DB = self.old

    def test_follow_up(self):
        first = self.client.post(
            "/api/ask", json={"question": "Is it profitable?"}
        ).json()
        second = self.client.post(
            "/api/ask", json={"question": "What about now?", **P, "parent": first["id"]}
        ).json()
        self.assertIn("Hold both campaigns", second["answer"])
        self.assertIn("−$484.45", second["answer"])
        self.assertIn("−$581.16", second["answer"])
        self.assertIn(
            "Change from previous settings", [x["title"] for x in second["sections"]]
        )

    def test_credential(self):
        r = self.client.post("/api/ask", json={"question": "gsk_" + "x" * 14})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.client.get("/api/runs").json(), [])

    def test_reach(self):
        self.assertIn("70% reach", ask("Targeting at 70% reach", P)["answer"])

    def test_zero(self):
        self.assertIn(
            "cannot fund", ask("What is the profit?", dict(P, budget=0))["answer"]
        )

    @patch.dict(os.environ, GROQ_API_KEY="mock")
    def test_queue(self):
        with patch("agent.remote", side_effect=[("scenario", 55), ("finish", 30)]):
            result = ask("Would sending these pay for itself?", P, True)
        self.assertEqual(
            list(result["evidence"]), ["quality", "experiment", "scenario"]
        )
        self.assertEqual(result["tokens"], 85)
        self.assertEqual(result["calls"], 2)

    @patch.dict(os.environ, GROQ_API_KEY="mock")
    def test_failure(self):
        resp = httpx.Response(401, request=httpx.Request("POST", "https://example.com"))
        with patch("agent.httpx.post", return_value=resp):
            result = ask("Profit?", P, True)
        self.assertIn("Key rejected", result["warning"])
        self.assertEqual(result["mode"], "Local fallback")
        self.assertIn("Hold both", result["answer"])

    def test_session(self):
        response = httpx.Response(
            200,
            request=httpx.Request("GET", "https://example.com"),
            json={"data": [{"id": provider.model()}]},
        )
        with patch.object(provider, "_session_key", None), patch(
            "provider.httpx.get", return_value=response
        ):
            self.assertIsNone(provider.connect("test-credential"))
            data = self.client.get("/api/data")
            self.assertTrue(data.json()["provider"])
            self.assertNotIn("test-credential", data.text)

    @patch.dict(os.environ, GROQ_API_KEY="mock")
    def test_invalid_tool(self):
        response = httpx.Response(
            200,
            request=httpx.Request("POST", "https://example.com"),
            json={
                "choices": [
                    {
                        "message": {
                            "tool_calls": [{"function": {"name": "execute_shell"}}]
                        }
                    }
                ]
            },
        )
        with patch("agent.httpx.post", return_value=response):
            result = ask("Conversion rates", P, True)
        self.assertEqual(result["mode"], "Local fallback")
        self.assertEqual(list(result["evidence"]), ["summary"])
