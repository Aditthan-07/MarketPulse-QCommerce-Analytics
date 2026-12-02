"""Verify schema, referential integrity, accounting, and SLA invariants."""

from __future__ import annotations

from src.validators import validate_all_tables


def test_all_economic_and_sla_invariants(mini_warehouse: dict[str, object]) -> None:
    tables = mini_warehouse["tables"]
    report = validate_all_tables(
        tables["dark_stores"],
        tables["skus"],
        tables["customers"],
        tables["orders"],
        tables["order_items"],
        tables["store_inventory_daily"],
        tables["ab_experiments"],
    )
    assert report.passed, f"Invariant failures: {report.errors}"
    assert report.checks_run >= 15


def test_counts_match_expected_generation(mini_warehouse: dict[str, object]) -> None:
    counts = mini_warehouse["counts"]
    assert counts["dark_stores"] == 18
    assert counts["skus"] == 120
    assert counts["customers"] == 300
    assert counts["orders"] == 1200
    assert counts["ab_experiments"] == 8000
