"""Pure Python inference using portable JSON weights. No pickle or network."""

from math import exp, log1p
from pathlib import Path
import json
import re
import unicodedata

BASE = Path(__file__).resolve().parent
LIMITS = {"sessions": 90, "views": 30, "saved": 1, "days": 90}
COVERAGE = ("none", "public", "private", "employer", "unknown")


def tokenize(value):
    return re.findall(
        "[a-z0-9]+",
        unicodedata.normalize("NFD", value.lower().replace("đ", "d"))
        .encode("ascii", "ignore")
        .decode(),
    )


def load_model():
    return json.loads((BASE / "models" / "weights.json").read_text(encoding="utf-8"))


def sigmoid(score):
    return 1 / (1 + exp(-max(-500, min(score, 500))))


def payment_probability(model, text):
    words = tokenize(text)
    terms = set(words + [a + " " + b for a, b in zip(words, words[1:])])
    m = model["payment"]
    return sigmoid(m["bias"] + sum(m["weights"].get(k, 0) for k in sorted(terms)))


def features(row):
    return [row["sessions"], log1p(row["views"]), row["saved"], row["days"]]


def route(row):
    if row.get("consent") != 1:
        return "blocked"
    if row.get("coverage") not in COVERAGE or row["coverage"] == "unknown":
        return "confirm"
    if row["coverage"] in ("employer", "private"):
        return "covered"
    return "compare" if row["coverage"] == "none" else "supplement"


def review(model, row):
    action = route(row)
    result = dict(action=action, probability=None, priority=False, contributions=None)
    if action not in ("compare", "supplement"):
        return result
    for key, limit in LIMITS.items():
        if type(row.get(key)) is not int or not 0 <= row[key] <= limit:
            raise ValueError(f"{key} must be an integer from 0 to {limit}")
    m = model["interest"]
    terms = [
        (v - mu) * w / s
        for v, mu, w, s in zip(features(row), m["means"], m["weights"], m["scales"])
    ]
    p = sigmoid(m["bias"] + sum(terms))
    return dict(
        action=action, probability=p, priority=p >= m["threshold"], contributions=terms
    )
