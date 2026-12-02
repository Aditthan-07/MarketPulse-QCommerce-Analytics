"""Category spoilage diagnostics and ABC-XYZ SKU velocity vs margin matrix."""

from __future__ import annotations

import numpy as np
import pandas as pd


def compute_category_spoilage(
    order_items_df: pd.DataFrame,
    skus_df: pd.DataFrame,
    inventory_df: pd.DataFrame,
) -> pd.DataFrame:
    """Compute category sales, net CM1, spoilage, and stockouts matching sql/04_sku_spoilage_abc_xyz.sql."""
    items_cat = order_items_df.merge(skus_df[["sku_id", "category"]], on="sku_id", how="left")
    item_totals = (
        items_cat.groupby("category", as_index=False)
        .agg(
            units_sold=("quantity", "sum"),
            net_sales_inr=("line_net_revenue", "sum"),
            total_cogs_inr=("line_cogs", "sum"),
            allocated_spoilage_inr=("line_spoilage_alloc", "sum"),
        )
    )
    item_totals["category_cm1_inr"] = (
        item_totals["net_sales_inr"] - item_totals["total_cogs_inr"] - item_totals["allocated_spoilage_inr"]
    )
    item_totals["net_cm1_margin_pct"] = (
        100.0 * item_totals["category_cm1_inr"] / item_totals["net_sales_inr"].replace(0, np.nan)
    )

    inv_totals = (
        inventory_df.groupby("category", as_index=False)
        .agg(
            total_spoiled_units=("spoiled_units", "sum"),
            total_stockouts=("stockout_events", "sum"),
            recorded_spoilage_loss_inr=("spoilage_loss_inr", "sum"),
        )
    )

    merged = item_totals.merge(inv_totals, on="category", how="inner")
    round_cols = [
        "net_sales_inr",
        "total_cogs_inr",
        "allocated_spoilage_inr",
        "category_cm1_inr",
        "net_cm1_margin_pct",
        "recorded_spoilage_loss_inr",
    ]
    merged[round_cols] = merged[round_cols].round(2)
    return merged.sort_values("net_sales_inr", ascending=False).reset_index(drop=True)


def compute_abc_xyz_matrix(
    order_items_df: pd.DataFrame,
    skus_df: pd.DataFrame,
    orders_df: pd.DataFrame,
) -> pd.DataFrame:
    """Classify all SKUs into ABC (revenue share) and XYZ (demand stability CV)."""
    items_dated = order_items_df.merge(orders_df[["order_id", "order_ts"]], on="order_id", how="left")
    items_dated["order_date"] = pd.to_datetime(items_dated["order_ts"]).dt.date

    daily_sku = (
        items_dated.groupby(["sku_id", "order_date"], as_index=False)["quantity"].sum()
    )
    cv_df = (
        daily_sku.groupby("sku_id", as_index=False)["quantity"]
        .agg(mean_daily="mean", std_daily="std")
    )
    cv_df["demand_cv"] = (cv_df["std_daily"].fillna(0.0) / cv_df["mean_daily"].replace(0, np.nan)).fillna(0.0)

    sku_perf = (
        order_items_df.groupby("sku_id", as_index=False)
        .agg(
            units_sold=("quantity", "sum"),
            net_sales_inr=("line_net_revenue", "sum"),
            cogs_inr=("line_cogs", "sum"),
            spoilage_inr=("line_spoilage_alloc", "sum"),
        )
        .merge(skus_df[["sku_id", "sku_name", "category", "is_perishable"]], on="sku_id", how="left")
        .merge(cv_df[["sku_id", "demand_cv"]], on="sku_id", how="left")
    )
    sku_perf["net_cm1_inr"] = sku_perf["net_sales_inr"] - sku_perf["cogs_inr"] - sku_perf["spoilage_inr"]

    sku_perf = sku_perf.sort_values("net_sales_inr", ascending=False).reset_index(drop=True)
    cum_share = sku_perf["net_sales_inr"].cumsum() / sku_perf["net_sales_inr"].sum()
    sku_perf["abc_class"] = np.where(cum_share <= 0.80, "A", np.where(cum_share <= 0.95, "B", "C"))
    sku_perf["xyz_class"] = np.where(
        sku_perf["demand_cv"] <= 0.45, "X", np.where(sku_perf["demand_cv"] <= 0.70, "Y", "Z")
    )
    sku_perf["abc_xyz"] = sku_perf["abc_class"] + "-" + sku_perf["xyz_class"]
    round_cols = ["net_sales_inr", "cogs_inr", "spoilage_inr", "net_cm1_inr", "demand_cv"]
    sku_perf[round_cols] = sku_perf[round_cols].round(2)
    return sku_perf
