"""Train the models and export portable JSON weights plus held-out metrics."""

import json
import numpy as np
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from scoring import BASE, tokenize, features, review, payment_probability
from cohorts import load
from evaluation import evaluate


def fit(tx, eligible):
    tr = (tx.split == "train").to_numpy()
    vectorizer = CountVectorizer(
        tokenizer=tokenize,
        token_pattern=None,
        lowercase=False,
        binary=True,
        ngram_range=(1, 2),
        min_df=3,
    )
    vectorizer.fit(tx.loc[tr, "description"])
    x = vectorizer.transform(tx.description)
    classifier = LogisticRegression(max_iter=500, tol=1e-8).fit(x[tr], tx.loc[tr, "medical"])
    pred = classifier.predict_proba(x)[:, 1]
    threshold, performance = evaluate(tx, "medical", pred)
    payment = dict(
        bias=float(classifier.intercept_[0]),
        threshold=threshold,
        weights=dict(zip(vectorizer.get_feature_names_out(), classifier.coef_[0].tolist())),
    )
    tr = (eligible.split == "train").to_numpy()
    x = np.array([features(row) for row in eligible.to_dict("records")])
    scaler = StandardScaler().fit(x[tr])
    x = scaler.transform(x)
    clf = LogisticRegression(max_iter=500).fit(x[tr], eligible.loc[tr, "requested"])
    response = clf.predict_proba(x)[:, 1]
    cutoff, performance2 = evaluate(eligible, "requested", response)
    interest = dict(
        bias=float(clf.intercept_[0]),
        weights=clf.coef_[0].tolist(),
        means=scaler.mean_.tolist(),
        scales=scaler.scale_.tolist(),
        threshold=cutoff,
    )
    model = dict(payment=payment, interest=interest)
    # Verify that exported weights reproduce scikit-learn on unseen customers.
    for idx in np.flatnonzero((eligible.split == "test").to_numpy()):
        assert (
            abs(review(model, eligible.iloc[idx].to_dict())["probability"] - response[idx])
            < 1e-10
        )
    for idx in np.flatnonzero((tx.split == "test").to_numpy())[::10]:
        assert abs(payment_probability(model, tx.iloc[idx].description) - pred[idx]) < 1e-10
    return model, dict(payment=performance, interest=performance2)


def main():
    _, tx, eligible = load()
    model, metrics = fit(tx, eligible)
    for path, obj in [("models/weights.json", model), ("reports/metrics.json", metrics)]:
        (BASE / path).parent.mkdir(exist_ok=True)
        (BASE / path).write_text(
            json.dumps(obj, indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
    for name, data in metrics.items():
        print(name, {k: round(v, 4) for k, v in data.items() if k != "calibration"})


if __name__ == "__main__":
    main()
