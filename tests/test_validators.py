"""Tests for ValidationSuite."""

import pandas as pd
import pytest

from datasentry import ValidationSuite, Rule


@pytest.fixture()
def df() -> pd.DataFrame:
    return pd.DataFrame({
        "age": [25, 30, None, 45, 200],
        "status": ["active", "inactive", "active", "pending", "active"],
        "email": ["a@b.com", "c@d.com", "e@f.com", "g@h.com", "i@j.com"],
        "score": [0.1, 0.5, 0.9, 0.3, 0.7],
    })


def test_not_null_pass(df):
    report = ValidationSuite().not_null("email").run(df)
    assert report.passed


def test_not_null_fail(df):
    report = ValidationSuite().not_null("age").run(df)
    assert not report.passed


def test_in_range_fail(df):
    report = ValidationSuite().in_range("age", 0, 120).run(df)
    assert not report.passed


def test_in_range_pass(df):
    report = ValidationSuite().in_range("score", 0.0, 1.0).run(df)
    assert report.passed


def test_unique(df):
    report = ValidationSuite().unique("email").run(df)
    assert report.passed


def test_allowed_values_pass(df):
    report = ValidationSuite().allowed_values("status", ["active", "inactive", "pending"]).run(df)
    assert report.passed


def test_allowed_values_fail(df):
    report = ValidationSuite().allowed_values("status", ["active", "inactive"]).run(df)
    assert not report.passed


def test_missing_column(df):
    report = ValidationSuite().not_null("nonexistent").run(df)
    assert not report.passed
    assert "not found" in report.results[0].message


def test_pass_fail_counts(df):
    report = (
        ValidationSuite()
        .not_null("email")
        .in_range("age", 0, 120)
        .run(df)
    )
    assert report.pass_count == 1
    assert report.fail_count == 1


def test_chained_rules(df):
    report = (
        ValidationSuite()
        .not_null("email")
        .unique("email")
        .in_range("score", 0, 1)
        .allowed_values("status", ["active", "inactive", "pending"])
        .run(df)
    )
    assert report.pass_count == 4
