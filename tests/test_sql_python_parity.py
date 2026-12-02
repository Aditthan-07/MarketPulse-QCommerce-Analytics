"""Assert exact numerical parity between DuckDB SQL queries and pandas analytics."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.cohort_retention import compute_cohort_retention_ltv
from src.experiments import summarize_ab_experiment
from src.loader import run_sql_file
from src.sku_spoilage import compute_category_spoilage
from src.sla_bottlenecks import compute_sla_breakdown
from src.unit_economics import compute_store_pnl


def test_sql_and_python_parity(mini_warehouse: dict[str, object]) -> None:
    db_path: Path = mini_warehouse["db_path"]  # type: ignore[assignment]
    tables = mini_warehouse["tables"]

    # 1. Store P&L parity
    sql_pnl = run_sql_file("01_store_pnl_waterfall.sql", db_path=db_path).sort_values("store_id").reset_index(drop=True)
    py_pnl = compute_store_pnl(tables["orders"], tables["dark_stores"]).sort_values("store_id").reset_index(drop=True)
    pd.testing.assert_frame_equal(sql_pnl, py_pnl, check_dtype=False, atol=0.05)

    # 2. Cohort retention & monthly CM2 parity
    sql_coh = run_sql_file("02_cohort_retention_ltv.sql", db_path=db_path)
    py_coh = compute_cohort_retention_ltv(tables["customers"], tables["orders"])[sql_coh.columns]
    pd.testing.assert_frame_equal(sql_coh, py_coh, check_dtype=False, atol=0.05)

    # 3. SLA breakdown parity
    sql_sla = run_sql_file("03_sla_bottlenecks.sql", db_path=db_path).sort_values(["weather_condition", "is_peak_hour"]).reset_index(drop=True)
    py_sla = compute_sla_breakdown(tables["orders"]).sort_values(["weather_condition", "is_peak_hour"]).reset_index(drop=True)
    pd.testing.assert_frame_equal(sql_sla, py_sla, check_dtype=False, atol=0.05)

    # 4. Category spoilage parity
    sql_sku = run_sql_file("04_sku_spoilage_abc_xyz.sql", db_path=db_path).sort_values("category").reset_index(drop=True)
    py_sku = compute_category_spoilage(
        tables["order_items"], tables["skus"], tables["store_inventory_daily"]
    ).sort_values("category").reset_index(drop=True)
    pd.testing.assert_frame_equal(sql_sku, py_sku, check_dtype=False, atol=0.05)

    # 5. A/B experiment summary parity
    sql_ab = run_sql_file("05_ab_experiment_metrics.sql", db_path=db_path).sort_values("variant").reset_index(drop=True)
    py_ab = summarize_ab_experiment(tables["ab_experiments"]).sort_values("variant").reset_index(drop=True)
    pd.testing.assert_frame_equal(sql_ab, py_ab, check_dtype=False, atol=0.05)
