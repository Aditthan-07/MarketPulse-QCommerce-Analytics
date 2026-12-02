"""Unified DuckDB and Parquet loader for MarketPulse analytics modules."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from src.config import DUCKDB_PATH, PROCESSED_DIR, SQL_DIR


def get_duckdb_connection(db_path: Path = DUCKDB_PATH, read_only: bool = True) -> duckdb.DuckDBPyConnection:
    """Return a DuckDB connection to the MarketPulse analytical warehouse."""
    if not db_path.exists():
        raise FileNotFoundError(
            f"DuckDB warehouse not found at {db_path}. Run `python scripts/build_dataset.py` first."
        )
    return duckdb.connect(str(db_path), read_only=read_only)


def run_sql_file(sql_filename: str, db_path: Path = DUCKDB_PATH) -> pd.DataFrame:
    """Execute a named SQL query from sql/ against DuckDB and return a DataFrame."""
    sql_path = SQL_DIR / sql_filename
    if not sql_path.exists():
        raise FileNotFoundError(f"SQL query not found: {sql_path}")
    query = sql_path.read_text(encoding="utf-8")
    con = get_duckdb_connection(db_path=db_path, read_only=True)
    try:
        return con.execute(query).df()
    finally:
        con.close()


def load_table(table_name: str, processed_dir: Path = PROCESSED_DIR) -> pd.DataFrame:
    """Load a processed Parquet table into a pandas DataFrame."""
    pq_path = processed_dir / f"{table_name}.parquet"
    if not pq_path.exists():
        raise FileNotFoundError(
            f"Processed Parquet file not found: {pq_path}. Run `python scripts/build_dataset.py` first."
        )
    return pd.read_parquet(pq_path)


def load_all_tables(processed_dir: Path = PROCESSED_DIR) -> dict[str, pd.DataFrame]:
    """Load all 7 analytical tables from processed Parquet files."""
    names = [
        "dark_stores",
        "skus",
        "customers",
        "orders",
        "order_items",
        "store_inventory_daily",
        "ab_experiments",
    ]
    return {name: load_table(name, processed_dir=processed_dir) for name in names}
