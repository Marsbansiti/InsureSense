"""Generate fictional customer snapshots, historical responses and bank debits."""

from pathlib import Path
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
# Each split has unique customers and a distinct merchant suffix pool.
COHORTS = [
    ("train", "2025-04-01", 8000, ["Lá Xanh", "Vân Lam", "Nắng Hồng", "Én Nhỏ"]),
    ("validation", "2025-08-01", 2500, ["Sao Gió", "Đông Mây"]),
    ("test", "2025-12-01", 2500, ["Lá Bạc", "Sông Đào"]),
    ("demo", "2026-04-01", 2000, ["Mây Vàng", "Đồi Trăng"]),
]
# Intentionally ambiguous POS records appear in both classes.
MED = [
    "Bệnh viện",
    "BV đa khoa",
    "PHONG KHAM",
    "Nhà thuốc",
    "Nha khoa",
    "THUOC TAY",
    "Trung tâm y tế",
    "PHARMACY",
    "KHAM BENH",
    "Viện phí",
]
OTHER = [
    "Siêu thị",
    "Cà phê",
    "Mini mart",
    "Cửa hàng tiện lợi",
    "Nhà sách",
    "Taxi",
    "Điện máy",
    "Học phí",
    "Tiền điện",
    "Gym",
    "Mỹ phẩm",
    "Nhà hàng",
    "Căng tin bệnh viện",
    "Bãi xe phòng khám",
    "Tạp hóa",
    "Xăng dầu",
]


def generate(seed=42):
    (BASE / "data").mkdir(exist_ok=True)
    rng = np.random.default_rng(seed)
    customers, transactions = [], []
    for split, date, n, suffixes in COHORTS:
        asof = pd.Timestamp(date)
        dates = [(asof - pd.Timedelta(days=d)).date().isoformat() for d in range(1, 91)]
        for _ in range(n):
            cid = f"VN{len(customers)+1:05}"
            opted = int(rng.random() < 0.77)
            coverage = rng.choice(
                ["none", "public", "private", "employer", "unknown"],
                p=[0.14, 0.38, 0.13, 0.16, 0.19],
            )
            activity = rng.normal()
            interest = rng.normal()
            sessions = min(90, rng.poisson(11 * np.exp(0.48 * activity)))
            views = min(30, rng.poisson(1.5 * np.exp(0.72 * interest + 0.12 * activity)))
            saved = int(rng.random() < 1 / (1 + np.exp(1.8 - interest)))
            days = min(90, int(rng.exponential(13 * np.exp(-0.6 * activity))))
            # All eligible historical customers saw an identical optional invitation.
            # Simulate a stochastic outcome using only prior app behaviour.
            response = None
            if opted and coverage in ("public", "none") and split != "demo":
                logit = (
                    -3.25
                    + 0.92 * np.log1p(views)
                    + 1.30 * saved
                    + 0.052 * min(sessions, 25)
                    - 0.039 * days
                    + rng.normal(0, 0.45)
                )
                response = int(rng.random() < 1 / (1 + np.exp(-logit)))
            customers.append(
                [cid, split, date, opted, coverage, sessions, views, saved, days, response]
            )
            # The fixture includes debits for everyone to test the consent filter.
            freq = rng.beta(1.25, 10)
            for _ in range(3 + rng.poisson(7)):
                medical = int(rng.random() < freq)
                ambiguous = rng.random() < 0.12
                merchant = "" if ambiguous else rng.choice(MED if medical else OTHER)
                if not ambiguous and rng.random() < 0.045:
                    merchant = rng.choice(["Dịch vụ", "Chăm sóc", "Trung tâm"])
                ref = f"{rng.choice(['POS','QR','THẺ','CK'])} {merchant} {rng.choice(suffixes)}".replace(
                    "  ", " "
                )
                amount = (
                    int(
                        np.clip(
                            np.round(rng.lognormal(6.15 if medical else 5.35, 1)), 10, 18000
                        )
                    )
                    * 1000
                )
                # A pharmacy also sells non-medical goods such as cosmetics.
                # The receipt category is unavailable to the text classifier.
                if merchant in ("Nhà thuốc", "PHARMACY") and len(transactions) % 5 == 0:
                    medical = 0
                transactions.append(
                    [cid, rng.choice(dates), ref, amount, medical if split != "demo" else None]
                )
    c = pd.DataFrame(
        customers,
        columns=[
            "id",
            "split",
            "as_of",
            "consent",
            "coverage",
            "sessions",
            "views",
            "saved",
            "days",
            "requested",
        ],
    )
    t = pd.DataFrame(transactions, columns=["id", "date", "description", "vnd", "medical"])
    c["requested"] = c.requested.astype("Int64")
    t["medical"] = t.medical.astype("Int64")
    for df, name in [(c, "customers"), (t, "transactions")]:
        df.to_csv(
            BASE / "data" / f"{name}.csv.gz",
            index=False,
            compression={"method": "gzip", "mtime": 0},
        )
    print(f"Generated {len(c):,} snapshots and {len(t):,} fictional debits.")


if __name__ == "__main__":
    generate()
