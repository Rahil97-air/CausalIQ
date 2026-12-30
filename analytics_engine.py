"""Fixed queries and reproducible estimates for the Hillstrom experiment."""

from pathlib import Path
from functools import lru_cache
import hashlib
import duckdb
import numpy as np
import pandas as pd
from scipy.stats import norm, chisquare
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FILE = Path(__file__).parent / "data/hillstrom.csv.gz"
ARMS = {"No E-Mail": "Control", "Mens E-Mail": "A", "Womens E-Mail": "B"}
Z = float(norm.ppf(1 - 0.05 / 6))  # three two-sided contrasts


def validate(d):
    required = [
        "segment",
        "visit",
        "conversion",
        "spend",
        "recency",
        "history",
        "mens",
        "womens",
        "newbie",
        "zip_code",
        "channel",
    ]
    if set(required) - set(d.columns):
        raise ValueError("Incomplete experiment schema")
    if d[required].isna().any().any() or set(d.segment) != set(ARMS):
        raise ValueError("Missing values or incorrect arms")
    if (
        not d[["visit", "conversion", "mens", "womens", "newbie"]]
        .isin([0, 1])
        .all()
        .all()
    ):
        raise ValueError("Invalid binary flag")
    amounts = d[["spend", "history", "recency"]].to_numpy()
    if not np.isfinite(amounts).all() or (amounts < 0).any():
        raise ValueError("Invalid amount")
    p = float(chisquare(d.segment.value_counts()).pvalue)
    if p < 0.001:
        raise ValueError("Review unexpected assignment imbalance")
    return p


def contrast(x, y):
    delta = x["rate"] - y["rate"]
    se = np.sqrt(sum(r["rate"] * (1 - r["rate"]) / r["n"] for r in (x, y)))
    pooled = (x["buyers"] + y["buyers"]) / (x["n"] + y["n"])
    null_se = np.sqrt(pooled * (1 - pooled) * (1 / x["n"] + 1 / y["n"]))
    return dict(
        pair=x["arm"] + " vs " + y["arm"],
        delta=delta,
        lo=delta - Z * se,
        hi=delta + Z * se,
        p=min(1.0, 6 * float(norm.sf(abs(delta) / null_se))),
    )


def logistic_scores(d, arm):
    """Compare on an untouched randomized holdout using a single fixed targeting fraction per row."""
    sample = d[d.arm.isin([arm, "Control"])].reset_index(drop=True)
    features = ["recency", "history", "mens", "womens", "newbie", "zip_code", "channel"]
    X = pd.get_dummies(sample[features], dtype=float)
    X.history = np.log1p(X.history)
    train, test = train_test_split(
        np.arange(len(X)), test_size=0.4, random_state=42, stratify=sample.arm
    )
    predictions = []
    for label in (arm, "Control"):
        idx = train[sample.arm.iloc[train].values == label]
        model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=500))
        model.fit(X.iloc[idx], sample.conversion.iloc[idx])
        predictions.append(model.predict_proba(X.iloc[test])[:, 1])
    return sample, X, train, test, predictions


def policy(d, arm):
    sample, _, _, test, predictions = logistic_scores(d, arm)
    treated = sample.arm.iloc[test].values == arm
    outcome = sample.conversion.iloc[test].to_numpy()
    # Inverse probability estimate of incremental purchases per eligible customer.
    effect = np.where(treated, 2.0, -2.0) * outcome
    scores = {"Uplift": predictions[0] - predictions[1], "Purchase": predictions[0]}
    rows = []
    for pct in [10, 20, 30, 50, 70, 100]:
        k = int(len(test) * pct / 100)
        row = {"pct": pct, "Random": float(effect.mean() * k / len(test) * 1000)}
        for key, score in scores.items():
            best = np.argsort(-score)[:k]
            value = np.zeros(len(test))
            value[best] = effect[best]
            row[key] = float(value.mean() * 1000)
            if key == "Uplift":
                row["error"] = float(1960 * value.std(ddof=1) / np.sqrt(len(test)))
        rows.append(row)
    return dict(arm=arm, n=len(test), buyers=int(outcome.sum()), rows=rows)


@lru_cache
def report():
    d = pd.read_csv(FILE)
    p = validate(d)
    d["arm"] = d.segment.map(ARMS)
    with duckdb.connect(":memory:") as con:
        con.register("customers", d)

        def query(extra=""):
            return con.execute(f"""
            SELECT {extra} arm, count(*) n, sum(conversion)::integer buyers,
              avg(conversion) rate, avg(visit) visits, avg(spend) revenue,
              var_samp(spend) variance
            FROM customers GROUP BY ALL ORDER BY arm DESC
            """).df().to_dict("records")

        rows = query()
        channels = query("channel,")
    by = {r["arm"]: r for r in rows}
    c, a, b = [by[k] for k in ["Control", "A", "B"]]
    return dict(
        n=len(d),
        hash=hashlib.sha256(FILE.read_bytes()).hexdigest(),
        balance=p,
        arms=[c, a, b],
        channels=channels,
        tests=[contrast(a, c), contrast(b, c), contrast(a, b)],
        policies=[policy(d, arm) for arm in ["A", "B"]],
    )


def simulate(budget, cost, margin):
    c, *arms = report()["arms"]
    # Scenario for a future cohort of up to 64,000 similar customers.
    n = min(report()["n"], int(round(budget * 100) / round(cost * 100)))
    results = []
    for r in arms:
        delta = r["revenue"] - c["revenue"]
        error = Z * np.sqrt(r["variance"] / r["n"] + c["variance"] / c["n"])
        net = n * (delta * margin - cost)
        results.append(
            dict(
                arm=r["arm"],
                contacts=n,
                outlay=n * cost,
                net=net,
                low=net - n * margin * error,
                high=net + n * margin * error,
                breakeven=delta * margin,
            )
        )
    return results
