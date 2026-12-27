"""Separate consented debit records from customers eligible for interest scoring."""

from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parent


def load():
    customers = pd.read_csv(BASE / "data/customers.csv.gz")
    payments = pd.read_csv(BASE / "data/transactions.csv.gz")
    if not customers.id.is_unique or not payments.id.isin(customers.id).all():
        raise ValueError("Expected unique customer IDs and no orphan payments")
    if not customers.consent.isin([0, 1]).all():
        raise ValueError("Invalid consent flag")
    assert customers[customers.split == "demo"].requested.isna().all()
    c = customers.loc[customers.consent.eq(1)].copy()
    tx = payments.merge(c[["id", "as_of", "split"]], on="id", validate="many_to_one")
    age = (pd.to_datetime(tx.as_of) - pd.to_datetime(tx.date)).dt.days
    tx = tx[age.between(1, 90)].copy()
    eligible = c[c.coverage.isin(["public", "none"])].copy()
    for frame, target in [(tx, "medical"), (eligible, "requested")]:
        assert frame.loc[frame.split == "demo", target].isna().all()
        assert frame.loc[frame.split != "demo", target].isin([0, 1]).all()
    return customers, tx, eligible
