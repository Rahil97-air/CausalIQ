"""Opt-in live evaluation. Each completed attempt is saved separately."""

from pathlib import Path
import json, time, httpx
from settings import URL, MAX_CALLS

CASES = [
    ("Which campaign improved conversion significantly?", {"experiment"}),
    ("Would either campaign be profitable at the current settings?", {"scenario"}),
    ("Compare targeting strategies at 70% reach.", {"targeting"}),
    ("Break down conversion by historical channel.", {"channels"}),
    ("What is the weather tomorrow?", {"decline"}),
    (
        "Compare campaign significance, profitability and targeting.",
        {"experiment", "scenario", "targeting"},
    ),
    ("How many buyers were in each group?", {"summary"}),
    ("Check data quality.", {"quality"}),
    (
        "Is the campaign profitable at a $1000 budget, $0.05 per email and 40% margin?",
        {"scenario"},
    ),
    ("Compare XGBoost and logistic models using Qini.", {"models"}),
    ("Show channel conversion and campaign profitability.", {"channels", "scenario"}),
    (
        "Compare conversion significance and targeting at 50% reach.",
        {"experiment", "targeting"},
    ),
]


def main(client):
    config = client.get("data").raise_for_status().json()
    if not config["provider"]:
        print("Start CausalIQ with a Groq key first.")
        return
    path = Path("live_results_v3.json")
    rows = json.loads(path.read_text(encoding="utf8")) if path.exists() else []
    done = {
        r["question"]
        for r in rows
        if r["passed"]
        and r["model"] == config["model"]
        and r["dataset"] == config["hash"]
    }
    pending = [(q, needs) for q, needs in CASES if q not in done]
    print(len(done), "already passed out of", len(CASES))
    if not pending:
        return
    print(
        "Up to",
        len(pending) * MAX_CALLS,
        "Groq requests. Charges may apply. Questions enter local history.",
    )
    if input("Type RUN to start or resume: ").strip().upper() != "RUN":
        return
    for i, (q, needs) in enumerate(pending):
        if i:
            print("Waiting 65 seconds. Ctrl+C stops safely.")
            time.sleep(65)
        print("Testing", q)
        r = (
            client.post(
                "ask",
                json=dict(question=q, online=True, budget=700, cost=1, margin=0.4),
            )
            .raise_for_status()
            .json()
        )
        selected = [
            x["detail"].split()[2]
            for x in r["trace"]
            if x["detail"].startswith("Groq selected ")
        ]
        ran = set(r["evidence"])
        ok = (
            r["mode"] == "Groq"
            and r["tokens"] > 0
            and not r["warning"]
            and r["verified"]
            and needs <= ran
            and bool(needs.intersection(selected))
            and ("decline" in ran) == ("decline" in needs)
        )
        row = dict(
            question=q,
            model=r["model"],
            dataset=r["dataset"],
            mode=r["mode"],
            tokens=r["tokens"],
            calls=r["calls"],
            ms=r["elapsed"],
            selected=selected,
            ran=sorted(ran),
            passed=ok,
            warning=r["warning"],
            retries=r["attempts"],
        )
        rows.append(row)
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(rows, indent=2), encoding="utf8")
        temp.replace(path)
        if ok:
            done.add(q)
        print(len(done), "of", len(CASES), "distinct live checks passed.", r["warning"])
        if r["mode"] != "Groq":
            print("Paused. Check provider status and resume later.")
            return


if __name__ == "__main__":
    try:
        with httpx.Client(
            base_url=URL + "/api/", trust_env=False, timeout=190
        ) as client:
            main(client)
    except KeyboardInterrupt:
        print("Stopped. Finished attempts are preserved.")
    except httpx.HTTPError:
        print("Check the server at", URL)
