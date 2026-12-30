import json, os, sqlite3, uuid, time
from contextlib import closing
from datetime import datetime, timezone
from typing import Literal
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from html import escape
from parameters import extract
from modeling import comparison, design
from settings import MAX_HISTORY, ROOT_DIR
from pydantic import ValidationError
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict
from analytics_engine import report, simulate
from agent import ask
import provider, re

api = FastAPI(title="CausalIQ")
DB = os.getenv("CAUSAL_DB", "runs.sqlite")


def db():
    con = sqlite3.connect(DB)
    con.execute(
        "CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, payload TEXT, status TEXT)"
    )
    return con


class Inputs(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    budget: float = Field(default=1000, ge=0, le=10000000, multiple_of=0.01)
    cost: float = Field(default=0.05, ge=0.01, le=100, multiple_of=0.01)
    margin: float = Field(default=0.4, ge=0, le=1)


class Question(Inputs):
    question: str = Field(min_length=2, max_length=500)
    online: bool = False
    explain: bool = False
    parent: str | None = Field(default=None, pattern="^[a-f0-9]{32}$")


@api.get("/api/data")
def data():
    return {**report(), "provider": bool(provider.key()), "model": provider.model()}


@api.post("/api/simulate")
def scenario(inputs: Inputs):
    return simulate(**inputs.model_dump())


@api.post("/api/ask")
def query(body: Question):
    start = time.perf_counter()
    if re.search(r"gsk_[a-zA-Z0-9_-]{8,}", body.question):
        raise HTTPException(400, "Remove the API key from your question.")
    inputs = body.model_dump(include={"budget", "cost", "margin"})
    context = {}
    if body.parent:
        with closing(db()) as con:
            row = con.execute(
                "SELECT payload FROM runs WHERE id=?", (body.parent,)
            ).fetchone()
        if not row:
            raise HTTPException(404, "Previous analysis was not found.")
        previous = json.loads(row[0])
        context = dict(
            question=previous["question"],
            inputs=previous["inputs"],
            tools=list(previous["evidence"]),
        )
        context["recent"] = (
            previous.get("context", {}).get("recent", [])
            + [
                dict(
                    question=previous["question"],
                    inputs=previous["inputs"],
                    tools=context["tools"],
                    reach=previous["reach"],
                )
            ]
        )[-MAX_HISTORY:]
        inputs = previous["inputs"].copy()
        inputs.update(
            {k: getattr(body, k) for k in body.model_fields_set if k in inputs}
        )
    try:
        inputs, changes = extract(body.question, inputs, context.get("inputs"))
        inputs = Inputs(**inputs).model_dump()
    except (ValueError, ValidationError) as exc:
        raise HTTPException(
            422,
            (
                "Check budget, cost and margin ranges."
                if isinstance(exc, ValidationError)
                else str(exc)
            ),
        )
    reach = int(changes.get("reach", context["recent"][-1]["reach"] if context else 30))
    result = ask(body.question, inputs, body.online, context, reach, body.explain)
    result["overrides"] = changes
    result["parent"] = body.parent
    result.update(
        id=uuid.uuid4().hex,
        created=datetime.now(timezone.utc).isoformat(),
        elapsed=round((time.perf_counter() - start) * 1000, 2),
        dataset=report()["hash"],
    )
    with closing(db()) as con, con:
        con.execute(
            "INSERT INTO runs VALUES (?,?,?)",
            (result["id"], json.dumps(result), "Pending"),
        )
    return dict(**result, status="Pending")


@api.get("/api/runs")
def logs():
    with closing(db()) as con:
        return [
            dict(**json.loads(p), status=s)
            for p, s in con.execute(
                "SELECT payload,status FROM runs ORDER BY rowid DESC LIMIT 50"
            )
        ]


@api.post("/api/review/{run_id}/{status}")
def review(run_id: str, status: Literal["Approved", "Rejected"]):
    with closing(db()) as con, con:
        row = con.execute("SELECT payload FROM runs WHERE id=?", (run_id,)).fetchone()
        if row and status == "Approved" and json.loads(row[0]).get("verified") is False:
            raise HTTPException(409, "Verification failed")
        if not con.execute(
            "UPDATE runs SET status=? WHERE id=? AND status='Pending'", (status, run_id)
        ).rowcount:
            raise HTTPException(409, "Already reviewed or unknown run")
    return {"status": status}


@api.get("/api/models")
def model_page():
    return comparison()


@api.get("/api/design")
def power(
    baseline: float = Query(gt=0, lt=100),
    lift: float = Query(gt=0, lt=100),
    power: float = Query(ge=50, le=99),
    comparisons: int = Query(ge=1, le=3),
    size: int = Query(ge=2, le=10000000),
):
    try:
        return design(baseline, lift, power, comparisons, size)
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@api.get("/api/benchmark")
def evaluation():
    filename = ROOT_DIR / "benchmark.json"
    return (
        json.loads(filename.read_text(encoding="utf-8"))
        if filename.exists()
        else {"total": 0, "passed": 0, "cases": []}
    )


@api.get("/api/report/{run_id}", response_class=HTMLResponse)
def download(run_id: str):
    with closing(db()) as con:
        row = con.execute(
            "SELECT payload,status FROM runs WHERE id=?", (run_id,)
        ).fetchone()
    if not row:
        raise HTTPException(404, "Unknown run")
    r = json.loads(row[0])
    parts = "".join(
        "<section><h2>"
        + escape(x["title"])
        + "</h2><p>"
        + escape(x["body"])
        + "</p></section>"
        for x in r["sections"]
    )
    html = f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>CausalIQ | Campaign report</title>
    <style>body{{font:16px/1.55 Arial;color:#123047;margin:5% auto;max-width:780px;padding:1em}}h2,small{{color:#006b60}}section{{break-inside:avoid}}p{{overflow-wrap:anywhere}}h1{{font-size:25px}}small{{font-weight:bold}}</style>
    <small>CAUSALIQ / HILLSTROM EMAIL EXPERIMENT · {escape(row[1])}</small><h1>{escape(r['question'])}</h1>
    <p>{escape(r['created'])} · {escape(r['mode'])} · {r['tokens']} tokens</p>
    <p>Budget ${r['inputs']['budget']:,.2f} · Email cost ${r['inputs']['cost']:.2f} · Margin {r['inputs']['margin']:.2%} · Reach {r['reach']}%</p>
    <p>{escape(r.get('warning',''))}</p>{parts}<hr><small>Two-week historical experiment · {escape(r['id'])}</small></html>"""
    return HTMLResponse(
        html,
        headers={
            "Content-Disposition": 'attachment; filename="CausalIQ-'
            + r["id"][:8]
            + '.html"',
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'",
        },
    )


api.mount("/", StaticFiles(directory="web", html=True))
