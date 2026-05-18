"""Configurable validation rules for DataSentry."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

import pandas as pd


@dataclass
class Rule:
    name: str
    column: str
    check: Callable[[pd.Series], bool]
    description: str = ""

    def evaluate(self, df: pd.DataFrame) -> "RuleResult":
        if self.column not in df.columns:
            return RuleResult(self.name, self.column, passed=False,
                              message=f"Column '{self.column}' not found")
        try:
            passed = bool(self.check(df[self.column]))
            return RuleResult(self.name, self.column, passed=passed,
                              message="OK" if passed else f"Rule '{self.name}' failed")
        except Exception as exc:
            return RuleResult(self.name, self.column, passed=False, message=str(exc))


@dataclass
class RuleResult:
    rule_name: str
    column: str
    passed: bool
    message: str = ""


class ValidationSuite:
    """Run a collection of Rules against a DataFrame."""

    def __init__(self, rules: list[Rule] | None = None):
        self.rules: list[Rule] = rules or []

    # ------------------------------------------------------------------
    # Builder helpers
    # ------------------------------------------------------------------

    def not_null(self, column: str, max_null_pct: float = 0.0) -> "ValidationSuite":
        self.rules.append(Rule(
            name=f"{column}_not_null",
            column=column,
            check=lambda s: s.isna().mean() <= max_null_pct,
            description=f"Null rate <= {max_null_pct * 100}%",
        ))
        return self

    def in_range(self, column: str, low: float, high: float) -> "ValidationSuite":
        self.rules.append(Rule(
            name=f"{column}_in_range",
            column=column,
            check=lambda s: s.dropna().between(low, high).all(),
            description=f"Values in [{low}, {high}]",
        ))
        return self

    def unique(self, column: str) -> "ValidationSuite":
        self.rules.append(Rule(
            name=f"{column}_unique",
            column=column,
            check=lambda s: s.dropna().is_unique,
            description="All non-null values are unique",
        ))
        return self

    def allowed_values(self, column: str, values: list[Any]) -> "ValidationSuite":
        value_set = set(values)
        self.rules.append(Rule(
            name=f"{column}_allowed_values",
            column=column,
            check=lambda s: s.dropna().isin(value_set).all(),
            description=f"Values in {values}",
        ))
        return self

    def min_length(self, column: str, length: int) -> "ValidationSuite":
        self.rules.append(Rule(
            name=f"{column}_min_length",
            column=column,
            check=lambda s: s.dropna().str.len().ge(length).all(),
            description=f"String length >= {length}",
        ))
        return self

    def add(self, rule: Rule) -> "ValidationSuite":
        self.rules.append(rule)
        return self

    # ------------------------------------------------------------------
    # Run
    # ------------------------------------------------------------------

    def run(self, df: pd.DataFrame) -> "ValidationReport":
        results = [rule.evaluate(df) for rule in self.rules]
        return ValidationReport(results)


@dataclass
class ValidationReport:
    results: list[RuleResult]

    @property
    def passed(self) -> bool:
        return all(r.passed for r in self.results)

    @property
    def pass_count(self) -> int:
        return sum(1 for r in self.results if r.passed)

    @property
    def fail_count(self) -> int:
        return sum(1 for r in self.results if not r.passed)

    def summary(self) -> str:
        lines = [f"Validation: {self.pass_count}/{len(self.results)} rules passed\n"]
        for r in self.results:
            icon = "✓" if r.passed else "✗"
            lines.append(f"  {icon} [{r.column}] {r.rule_name}: {r.message}")
        return "\n".join(lines)
