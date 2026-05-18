"""Quick demo — generates a messy dataset, profiles it, and validates it."""

import numpy as np
import pandas as pd

from datasentry import DataProfiler, ValidationSuite, HTMLReporter

rng = np.random.default_rng(42)
n = 500

df = pd.DataFrame({
    "customer_id": range(n),
    "age": np.where(rng.random(n) < 0.08, np.nan, rng.integers(18, 85, n).astype(float)),
    "annual_spend": rng.normal(2400, 800, n),
    "region": rng.choice(["North", "South", "East", "West", None], n, p=[0.3, 0.3, 0.2, 0.15, 0.05]),
    "churn": rng.choice([0, 1], n, p=[0.8, 0.2]),
    "signup_date": pd.date_range("2019-01-01", periods=n, freq="12h"),
    "discount_code": ["SAVE10"] * 10 + [None] * (n - 10),  # near-constant
})

# inject outliers
df.loc[rng.choice(n, 5), "annual_spend"] = 50_000

print("=== Profiling ===")
profiler = DataProfiler()
profile = profiler.profile(df, name="customer_data.csv")

for col in profile.columns:
    status = "⚠ " + " | ".join(col.warnings) if col.warnings else "✓"
    print(f"  {col.name:20s}  missing={col.missing_pct:5.1f}%  {status}")

print(f"\nDuplicates: {profile.duplicate_rows}")

print("\n=== Validation ===")
report = (
    ValidationSuite()
    .not_null("customer_id")
    .not_null("age", max_null_pct=0.10)
    .in_range("churn", 0, 1)
    .allowed_values("region", ["North", "South", "East", "West"])
    .unique("customer_id")
    .run(df)
)
print(report.summary())

print("\n=== Generating HTML Report ===")
out = HTMLReporter().render(profile, "customer_report.html")
print(f"Report saved → {out}")
