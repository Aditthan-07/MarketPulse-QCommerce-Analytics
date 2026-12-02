"""Shared pytest fixtures building a deterministic MarketPulse mini-warehouse."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts.build_dataset import build_all
from src.loader import load_all_tables


@pytest.fixture(scope="session")
def mini_warehouse(tmp_path_factory: pytest.TempPathFactory) -> dict[str, object]:
    """Build a deterministic 300-customer, 1,200-order DuckDB + Parquet dataset for fast tests."""
    tmp_dir: Path = tmp_path_factory.mktemp("marketpulse_test")
    db_path = tmp_dir / "test_marketpulse.duckdb"
    # Build into a temporary processed directory so tests remain self-contained in CI
    import scripts.build_dataset as bd

    orig_raw, orig_proc, orig_wh = bd.RAW_DIR, bd.PROCESSED_DIR, bd.WAREHOUSE_DIR
    bd.RAW_DIR = tmp_dir / "raw"
    bd.PROCESSED_DIR = tmp_dir / "processed"
    bd.WAREHOUSE_DIR = tmp_dir / "warehouse"
    try:
        counts = build_all(seed=42, n_customers=300, n_orders=1200, duckdb_path=db_path)
    finally:
        bd.RAW_DIR, bd.PROCESSED_DIR, bd.WAREHOUSE_DIR = orig_raw, orig_proc, orig_wh

    tables = load_all_tables(processed_dir=tmp_dir / "processed")
    return {"db_path": db_path, "processed_dir": tmp_dir / "processed", "counts": counts, "tables": tables}
