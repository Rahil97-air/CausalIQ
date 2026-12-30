"""Recognize explicit business settings, reject ambiguous or unsupported quantities."""

import re
from decimal import Decimal, ROUND_HALF_UP
from settings import REACHES


def extract(question, values, previous=None):
    q = question.lower().replace("−", "-")
    q = re.sub(r"(?<=\d),(?=\d{3}\b)", "", q)
    values = values.copy()
    changes = {}

    def set_value(key, x):
        if key in changes and changes[key] != x:
            raise ValueError("Use one value for each setting per question.")
        changes[key] = x

    money = r"(-?\d+(?:\.\d+)?)"
    for key, label in [
        ("budget", r"budget"),
        ("cost", r"(?:cost per (?:email|contact)|email cost|contact cost)"),
    ]:
        for pat in [
            label + r"\s*(?:(?:of|is|to|=|:)\s*)?\$?" + money + r"(?![\d%]|\.\d)",
            r"\$?" + money + r"\s*" + label + r"\b",
        ]:
            for m in re.finditer(pat, q):
                set_value(key, float(m[1]))
    for m in re.finditer(r"\$?" + money + r"\s*(?:per|/)\s*(?:email|contact)\b", q):
        set_value("cost", float(m[1]))
    for label, key in [("(?:gross )?margin", "margin"), ("reach|coverage", "reach")]:
        for pat in [
            r"(?:" + label + r")\s*(?:(?:of|is|to|=|:)\s*)?" + money + r"\s*%",
            money + r"\s*%\s*(?:" + label + r")",
        ]:
            for m in re.finditer(pat, q):
                set_value(key, float(m[1]) / (100 if key == "margin" else 1))
    if re.search(r"target|rank|uplift|reach", q) and "reach" not in changes:
        m = re.search(
            r"(?:at|top|target|contact)\s+" + money + r"\s*%(?!\s*(?:gross )?margin)", q
        )
        if m:
            set_value("reach", float(m[1]))
    m = re.search(
        r"(reduce|cut|lower|increase|raise|drop|decrease)\w* (?:the |my |our )?budget by "
        + money
        + "%",
        q,
    )
    if m:
        base = (previous or values)["budget"]
        sign = 1 if m[1] in ("increase", "raise") else -1
        result = Decimal(str(base)) * (1 + sign * Decimal(m[2]) / 100)
        set_value(
            "budget", float(result.quantize(Decimal(".01"), rounding=ROUND_HALF_UP))
        )
    if "reach" in changes and changes["reach"] not in REACHES:
        raise ValueError("Choose reach of 10, 20, 30, 50, 70 or 100 percent.")
    if re.search(r"\d\s*[km]\b|[€£₹]|\d\s*(?:million|thousand)\b", q):
        raise ValueError("Enter full dollar amounts, for example $1000 budget.")
    if q.count("$") > sum(k in changes for k in ("budget", "cost")):
        raise ValueError(
            "Label each amount, for example $700 budget and $0.05 per email."
        )
    values.update({k: v for k, v in changes.items() if k != "reach"})
    return values, changes
