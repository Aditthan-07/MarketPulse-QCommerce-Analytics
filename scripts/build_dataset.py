"""Build raw CSVs, processed Parquet tables, and the DuckDB analytical warehouse."""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb
import numpy as np

from src.config import (
    DEFAULT_N_CUSTOMERS,
    DEFAULT_N_ORDERS,
    DEFAULT_SEED,
    DUCKDB_PATH,
    PROCESSED_DIR,
    RAW_DIR,
    WAREHOUSE_DIR,
)
from src.data_gen.experiments_sim import generate_ab_experiments
from src.data_gen.orders_sim import generate_orders_and_items
from src.data_gen.reference import generate_customers, generate_dark_stores, generate_skus
from src.validators import validate_all_tables


def build_all(
    seed: int = DEFAULT_SEED,
    n_customers: int = DEFAULT_N_CUSTOMERS,
    n_orders: int = DEFAULT_N_ORDERS,
    duckdb_path: Path = DUCKDB_PATH,
) -> dict[str, int]:
    """Generate, validate, and persist all MarketPulse tables."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    WAREHOUSE_DIR.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(seed)

    stores_df = generate_dark_stores(rng)
    skus_df = generate_skus()
    customers_df = generate_customers(rng, n_customers, stores_df)
    orders_df, items_df, inventory_df = generate_orders_and_items(
        rng, n_orders, stores_df, skus_df, customers_df
    )
    ab_df = generate_ab_experiments(rng, customers_df, n_sessions=8000)

    report = validate_all_tables(
        stores_df, skus_df, customers_df, orders_df, items_df, inventory_df, ab_df
    )
    if not report.passed:
        raise ValueError(f"Validation failed: {report.errors}")

    tables = {
        "dark_stores": stores_df,
        "skus": skus_df,
        "customers": customers_df,
        "orders": orders_df,
        "order_items": items_df,
        "store_inventory_daily": inventory_df,
        "ab_experiments": ab_df,
    }

    for name, df in tables.items():
        df.to_csv(RAW_DIR / f"{name}.csv", index=False)
        df.to_parquet(PROCESSED_DIR / f"{name}.parquet", index=False)

    if duckdb_path.exists():
        duckdb_path.unlink()

    con = duckdb.connect(str(duckdb_path))
    try:
        for name, df in tables.items():
            con.register(f"tmp_{name}", df)
            con.execute(f"CREATE TABLE {name} AS SELECT * FROM tmp_{name}")
            con.unregister(f"tmp_{name}")
    finally:
        con.close()

    return {name: len(df) for name, df in tables.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description="Build MarketPulse dataset and DuckDB warehouse.")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--customers", type=int, default=DEFAULT_N_CUSTOMERS)
    parser.add_argument("--orders", type=int, default=DEFAULT_N_ORDERS)
    args = parser.parse_args()

    counts = build_all(seed=args.seed, n_customers=args.customers, n_orders=args.orders)
    print("Built and validated MarketPulse tables:")
    for name, count in counts.items():
        print(f"  - {name}: {count:,} rows")
    print(f"DuckDB warehouse ready at: {DUCKDB_PATH}")


if __name__ == "__main__":
    main()
