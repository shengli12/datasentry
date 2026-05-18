"""Core dataset profiling logic."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


@dataclass
class ColumnProfile:
    name: str
    dtype: str
    count: int
    missing: int
    missing_pct: float
    unique: int
    unique_pct: float
    sample_values: list[Any]
    stats: dict[str, Any] = field(default_factory=dict)
    outlier_count: int = 0
    warnings: list[str] = field(default_factory=list)


@dataclass
class DatasetProfile:
    shape: tuple[int, int]
    memory_mb: float
    duplicate_rows: int
    columns: list[ColumnProfile]
    source: str = ""


class DataProfiler:
    """Profile a pandas DataFrame and surface data quality issues."""

    OUTLIER_THRESHOLD = 1.5  # IQR multiplier

    def __init__(self, sample_size: int | None = None):
        self.sample_size = sample_size

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def profile(self, df: pd.DataFrame, name: str = "dataset") -> DatasetProfile:
        if self.sample_size and len(df) > self.sample_size:
            df = df.sample(self.sample_size, random_state=42)

        return DatasetProfile(
            shape=df.shape,
            memory_mb=round(df.memory_usage(deep=True).sum() / 1_048_576, 3),
            duplicate_rows=int(df.duplicated().sum()),
            columns=[self._profile_column(df, col) for col in df.columns],
            source=name,
        )

    def from_file(self, path: str | Path) -> DatasetProfile:
        path = Path(path)
        readers = {
            ".csv": pd.read_csv,
            ".tsv": lambda p: pd.read_csv(p, sep="\t"),
            ".json": pd.read_json,
            ".parquet": pd.read_parquet,
            ".xlsx": pd.read_excel,
            ".xls": pd.read_excel,
        }
        reader = readers.get(path.suffix.lower())
        if reader is None:
            raise ValueError(f"Unsupported file type: {path.suffix}")
        return self.profile(reader(path), name=path.name)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _profile_column(self, df: pd.DataFrame, col: str) -> ColumnProfile:
        series = df[col]
        total = len(series)
        missing = int(series.isna().sum())
        unique = int(series.nunique(dropna=True))
        sample = series.dropna().head(5).tolist()

        profile = ColumnProfile(
            name=col,
            dtype=str(series.dtype),
            count=total,
            missing=missing,
            missing_pct=round(missing / total * 100, 2) if total else 0,
            unique=unique,
            unique_pct=round(unique / (total - missing) * 100, 2) if (total - missing) else 0,
            sample_values=sample,
        )

        if pd.api.types.is_numeric_dtype(series):
            profile.stats = self._numeric_stats(series.dropna())
            profile.outlier_count = self._count_outliers(series.dropna())

        elif pd.api.types.is_string_dtype(series) or pd.api.types.is_object_dtype(series):
            profile.stats = self._string_stats(series.dropna())

        elif pd.api.types.is_datetime64_any_dtype(series):
            profile.stats = self._datetime_stats(series.dropna())

        self._add_warnings(profile)
        return profile

    def _numeric_stats(self, s: pd.Series) -> dict:
        q1, q3 = s.quantile(0.25), s.quantile(0.75)
        return {
            "mean": round(float(s.mean()), 4),
            "median": round(float(s.median()), 4),
            "std": round(float(s.std()), 4),
            "min": round(float(s.min()), 4),
            "max": round(float(s.max()), 4),
            "q1": round(float(q1), 4),
            "q3": round(float(q3), 4),
            "skewness": round(float(s.skew()), 4),
        }

    def _string_stats(self, s: pd.Series) -> dict:
        lengths = s.str.len()
        top = s.value_counts().head(5).to_dict()
        return {
            "avg_length": round(float(lengths.mean()), 2),
            "max_length": int(lengths.max()),
            "min_length": int(lengths.min()),
            "top_values": {str(k): int(v) for k, v in top.items()},
        }

    def _datetime_stats(self, s: pd.Series) -> dict:
        return {
            "min": str(s.min()),
            "max": str(s.max()),
            "range_days": (s.max() - s.min()).days,
        }

    def _count_outliers(self, s: pd.Series) -> int:
        q1, q3 = s.quantile(0.25), s.quantile(0.75)
        iqr = q3 - q1
        return int(((s < q1 - self.OUTLIER_THRESHOLD * iqr) | (s > q3 + self.OUTLIER_THRESHOLD * iqr)).sum())

    def _add_warnings(self, p: ColumnProfile) -> None:
        if p.missing_pct > 30:
            p.warnings.append(f"High missing rate: {p.missing_pct}%")
        if p.unique_pct == 100 and p.count > 10:
            p.warnings.append("All values unique — possible ID column")
        if p.unique == 1:
            p.warnings.append("Constant column — zero variance")
        if p.outlier_count > 0:
            pct = round(p.outlier_count / p.count * 100, 1)
            p.warnings.append(f"{p.outlier_count} outliers detected ({pct}%)")
