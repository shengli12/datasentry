"""Tests for DataProfiler."""

import numpy as np
import pandas as pd
import pytest

from datasentry import DataProfiler


@pytest.fixture()
def sample_df() -> pd.DataFrame:
    rng = np.random.default_rng(0)
    df = pd.DataFrame({
        "id": range(100),
        "age": rng.integers(18, 80, 100).astype(float),
        "salary": rng.normal(50_000, 15_000, 100),
        "department": rng.choice(["Engineering", "Sales", "HR", "Marketing"], 100),
        "score": rng.uniform(0, 1, 100),
    })
    df.loc[5:15, "salary"] = np.nan
    df.loc[20, "age"] = 999  # outlier
    return df


def test_shape(sample_df):
    profile = DataProfiler().profile(sample_df)
    assert profile.shape == (100, 5)


def test_missing_detection(sample_df):
    profile = DataProfiler().profile(sample_df)
    salary_col = next(c for c in profile.columns if c.name == "salary")
    assert salary_col.missing == 11
    assert salary_col.missing_pct == 11.0


def test_outlier_detection(sample_df):
    profile = DataProfiler().profile(sample_df)
    age_col = next(c for c in profile.columns if c.name == "age")
    assert age_col.outlier_count >= 1


def test_unique_id_warning(sample_df):
    profile = DataProfiler().profile(sample_df)
    id_col = next(c for c in profile.columns if c.name == "id")
    assert any("unique" in w.lower() for w in id_col.warnings)


def test_numeric_stats_keys(sample_df):
    profile = DataProfiler().profile(sample_df)
    age_col = next(c for c in profile.columns if c.name == "age")
    for key in ("mean", "median", "std", "min", "max"):
        assert key in age_col.stats


def test_string_stats(sample_df):
    profile = DataProfiler().profile(sample_df)
    dept_col = next(c for c in profile.columns if c.name == "department")
    assert "top_values" in dept_col.stats


def test_duplicate_rows():
    df = pd.DataFrame({"a": [1, 1, 2], "b": ["x", "x", "y"]})
    profile = DataProfiler().profile(df)
    assert profile.duplicate_rows == 1


def test_sample_size():
    df = pd.DataFrame({"x": range(1000)})
    profile = DataProfiler(sample_size=100).profile(df)
    assert profile.shape[0] == 100
