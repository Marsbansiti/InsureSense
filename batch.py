"""Aggregate consented payments with SQLite and export results for synthetic profiles."""

from contextlib import closing
import sqlite3
import pandas as pd
from cohorts import load
from scoring import BASE, load_model, review, payment_probability


def demo(customers, tx, model):
    rows = customers.loc[customers.split == "demo"].drop(
        columns=["requested", "split", "as_of"]
    )
    t = tx.loc[tx.split == "demo", ["id", "date", "description", "vnd"]].copy()
    t["probability"] = t.description.map(
        {s: payment_probability(model, s) for s in t.description.unique()}
    )
    with closing(sqlite3.connect(":memory:")) as db:
        rows.to_sql("customers", db, index=False)
        t.to_sql("debits", db, index=False)
        sql = (BASE / "summary.sql").read_text(encoding="utf-8")
        summary = pd.read_sql_query(sql, db, params={"cutoff": model["payment"]["threshold"]})
    report = []
    for row in summary.to_dict("records"):
        result = review(model, row)
        report.append(
            dict(
                id=row["id"],
                action=result["action"],
                probability=result["probability"],
                above_threshold=result["priority"],
                likely_payments=row["matches"],
                estimated_vnd=row["spend"],
            )
        )
    df = pd.DataFrame(report)
    for col in ["likely_payments", "estimated_vnd"]:
        df[col] = df[col].astype("Int64")
    return df


if __name__ == "__main__":
    customers, tx, _ = load()
    df = demo(customers, tx, load_model())
    matches = df[(df.action == "compare") & (df.likely_payments > 0)]
    (BASE / "reports").mkdir(exist_ok=True)
    df.to_csv(BASE / "reports/demo_predictions.csv", index=False, float_format="%.6f")
    matches.to_csv(BASE / "reports/matches.csv", index=False, float_format="%.6f")
    print(
        f"{len(df)} synthetic profiles. {len(matches)} report no cover and have a likely healthcare debit."
    )
