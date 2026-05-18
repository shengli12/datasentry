# DataSentry

**Automated data quality profiling and validation — from messy CSV to beautiful HTML report in one command.**

![CI](https://github.com/shengli12/datasentry/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

---

## What it does

DataSentry scans any tabular dataset and surfaces quality problems you'd otherwise find the hard way in production:

| Check | Detail |
|---|---|
| Missing values | Per-column % with severity levels |
| Outlier detection | IQR-based flagging |
| Duplicate rows | Full-row deduplication count |
| Constant columns | Zero-variance detection |
| ID column detection | 100% unique non-numeric columns |
| String stats | Length distribution, top values |
| Datetime range | Min / max / span in days |

Then it renders everything into a **self-contained dark-mode HTML report** — no server needed, just open the file.

---

## Quickstart

```bash
pip install datasentry
datasentry my_data.csv -o report.html
```

Or use the Python API:

```python
from datasentry import DataProfiler, ValidationSuite, HTMLReporter
import pandas as pd

df = pd.read_csv("sales.csv")

# Profile
profile = DataProfiler().profile(df, name="sales.csv")
HTMLReporter().render(profile, "report.html")

# Validate
report = (
    ValidationSuite()
    .not_null("customer_id")
    .in_range("age", 0, 120)
    .allowed_values("status", ["active", "inactive"])
    .unique("customer_id")
    .run(df)
)
print(report.summary())
```

---

## Supported formats

| Format | Extension |
|---|---|
| CSV | `.csv` |
| TSV | `.tsv` |
| JSON | `.json` |
| Parquet | `.parquet` |
| Excel | `.xlsx`, `.xls` |

---

## CLI reference

```
datasentry <file> [-o OUTPUT] [--sample N]

Arguments:
  file              Path to your data file
  -o, --output      Output HTML path (default: report.html)
  --sample N        Profile a random N-row sample (faster for large files)
```

---

## Validation rules

Chain rules in a fluent style:

```python
suite = (
    ValidationSuite()
    .not_null("email")                          # no nulls allowed
    .not_null("age", max_null_pct=0.05)         # up to 5% nulls ok
    .in_range("score", 0.0, 1.0)               # value bounds
    .unique("user_id")                          # uniqueness
    .allowed_values("country", ["SE","US","UK"])# categorical set
    .min_length("phone", 10)                    # string length
)

report = suite.run(df)
print(f"Passed: {report.pass_count}/{len(report.results)}")
```

---

## Development

```bash
git clone https://github.com/shengli12/datasentry
cd datasentry
pip install -e ".[dev]"
pytest
```

---

## Project structure

```
datasentry/
├── datasentry/
│   ├── profiler.py     # Core column-by-column analysis
│   ├── validators.py   # Fluent rule DSL + ValidationSuite
│   ├── reporter.py     # Self-contained HTML report generator
│   └── cli.py          # datasentry CLI entry point
├── tests/
│   ├── test_profiler.py
│   └── test_validators.py
├── examples/
│   └── demo.py
└── pyproject.toml
```

---

## License

MIT
