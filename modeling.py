"""Held-out policy evaluation with a common randomization-based estimand."""

from functools import lru_cache
import numpy as np
import pandas as pd
from scipy.stats import norm
from sklearn.linear_model import LogisticRegression

from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier
from analytics_engine import FILE, ARMS, validate, logistic_scores


def design(baseline, lift, power, comparisons, size):
    # Equal-sized groups, two-sided normal approximation, Bonferroni.
    p = baseline / 100
    q = p + lift / 100
    if not 0 < p < q < 1:
        raise ValueError("Choose a positive lift and a final rate below 100%.")
    mid = (p + q) / 2
    threshold = norm.ppf(1 - 0.025 / comparisons) * np.sqrt(2 * mid * (1 - mid))
    sd = np.sqrt(p * (1 - p) + q * (1 - q))
    n = int(np.ceil(((threshold + norm.ppf(power / 100) * sd) / (q - p)) ** 2))
    signal = np.sqrt(size) * (q - p)
    return dict(
        per_arm=n,
        power=float(
            norm.cdf((signal - threshold) / sd) + norm.cdf((-signal - threshold) / sd)
        ),
    )


def learner(kind):
    if kind == "Logistic":
        return LogisticRegression(max_iter=600)
    return XGBClassifier(
        n_estimators=65,
        max_depth=3,
        learning_rate=0.065,
        min_child_weight=5,
        reg_lambda=3,
        n_jobs=2,
        random_state=42,
        tree_method="hist",
    )


def evaluate(d, arm):
    sample, X, train, test, logit = logistic_scores(d, arm)
    X = StandardScaler().fit(X.iloc[train]).transform(X)
    y = sample.conversion.to_numpy()
    t = (sample.arm == arm).astype(int).to_numpy()

    def augment(x, z):
        # Include assignment interactions for the linear S-learner.
        z = np.broadcast_to(z, (len(x),))
        return np.column_stack([x, z, x * z[:, None]])

    ranks = {}
    for kind in ["Logistic", "XGBoost"]:
        preds = logit if kind == "Logistic" else []
        for group in ([] if preds else [1, 0]):
            idx = train[t[train] == group]
            model = learner(kind).fit(X[idx], y[idx])
            preds.append(model.predict_proba(X[test])[:, 1].astype(float))
        ranks[kind + " T"] = preds[0] - preds[1]
        if kind == "Logistic":
            ranks["Purchase"] = preds[0]
        single = learner(kind).fit(augment(X[train], t[train]), y[train])
        ranks[kind + " S"] = (
            single.predict_proba(augment(X[test], 1))[:, 1]
            - single.predict_proba(augment(X[test], 0))[:, 1]
        )
    n = len(test)
    value = np.where(t[test] == 1, 2.0, -2.0) * y[test] * 1000
    full = value.mean()
    result = []
    policies = []
    for name, score in ranks.items():
        order = np.argsort(-score)
        curve = np.r_[0, np.cumsum(value[order]) / n]
        auuc = np.trapezoid(curve, dx=1 / n)
        result.append(
            dict(
                name=name,
                auuc=float(auuc),
                qini=float(auuc - full / 2),
                points=[float(curve[n * i // 100]) for i in range(0, 101, 5)],
            )
        )
        mask = np.zeros(n)
        mask[order[: int(0.3 * n)]] = 1
        policies.append((mask - int(0.3 * n) / n) * value)
    # Same resampled customers for every rule. Collapse the zero-contribution rows.
    M = np.array(policies).T
    values, counts = np.unique(M, axis=0, return_counts=True)
    boot = np.random.default_rng(73).multinomial(n, counts / n, size=2000) @ values / n
    for j, r in enumerate(result):
        r.update(
            gain=float(M[:, j].mean()),
            ci=np.quantile(boot[:, j], [0.025, 0.975]).tolist(),
            versus_purchase=float((M[:, j] - M[:, 1]).mean()),
            paired=np.quantile(boot[:, j] - boot[:, 1], [0.025, 0.975]).tolist(),
        )
    return dict(
        arm=arm, full=float(full), n=n, buyers=int(y[test].sum()), models=result
    )


@lru_cache
def comparison():
    d = pd.read_csv(FILE)
    validate(d)
    d["arm"] = d.segment.map(ARMS)
    return [evaluate(d, a) for a in ["A", "B"]]
