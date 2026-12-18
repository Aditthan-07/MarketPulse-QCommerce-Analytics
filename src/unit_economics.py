"""Store P&L waterfall, AOV breakeven curve, and interactive unit-economics simulator."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import PAYMENT_GATEWAY_RATE


def compute_store_pnl(orders_df: pd.DataFrame, stores_df: pd.DataFrame) -> pd.DataFrame:
    """Compute store-level unit economics matching sql/01_store_pnl_waterfall.sql."""
    merged = orders_df.merge(
        stores_df[["store_id", "city", "city_tier", "zone_type", "store_age_months"]],
        on="store_id",
        how="left",
    )
    grouped = (
        merged.groupby(["store_id", "city", "city_tier", "zone_type", "store_age_months"], as_index=False)
        .agg(
            total_orders=("order_id", "count"),
            avg_gmv_mrp=("gmv_mrp", "mean"),
            avg_aov=("net_item_revenue", "mean"),
            avg_net_revenue=("net_revenue", "mean"),
            avg_cm1=("cm1", "mean"),
            avg_cm2=("cm2", "mean"),
            avg_cm3=("cm3", "mean"),
            total_cm2_inr=("cm2", "sum"),
            total_cm3_inr=("cm3", "sum"),
        )
    )
    grouped["cm1_pct"] = 100.0 * grouped["avg_cm1"] / grouped["avg_net_revenue"].replace(0, np.nan)
    grouped["cm2_pct"] = 100.0 * grouped["avg_cm2"] / grouped["avg_net_revenue"].replace(0, np.nan)
    grouped["cm3_pct"] = 100.0 * grouped["avg_cm3"] / grouped["avg_net_revenue"].replace(0, np.nan)

    round_cols = [
        "avg_gmv_mrp",
        "avg_aov",
        "avg_net_revenue",
        "avg_cm1",
        "avg_cm2",
        "avg_cm3",
        "total_cm2_inr",
        "total_cm3_inr",
        "cm1_pct",
        "cm2_pct",
        "cm3_pct",
    ]
    grouped[round_cols] = grouped[round_cols].round(2)
    return grouped.sort_values("total_cm3_inr", ascending=False).reset_index(drop=True)


def compute_order_waterfall(orders_df: pd.DataFrame) -> pd.DataFrame:
    """Build per-order average P&L bridge from GMV MRP to CM3."""
    fees_avg = (orders_df["delivery_fee"] + orders_df["rain_surge_fee"] + orders_df["handling_fee"]).mean()
    rows = [
        ("GMV (MRP)", float(orders_df["gmv_mrp"].mean()), "positive"),
        ("Item Discounts", -float(orders_df["item_discount"].mean()), "negative"),
        ("Net Item Revenue (AOV)", float(orders_df["net_item_revenue"].mean()), "subtotal"),
        ("Delivery + Surge + Handling Fees", float(fees_avg), "positive"),
        ("Net Revenue", float(orders_df["net_revenue"].mean()), "subtotal"),
        ("COGS", -float(orders_df["cogs"].mean()), "negative"),
        ("Perishable Spoilage", -float(orders_df["spoilage_alloc"].mean()), "negative"),
        ("CM1 (Gross Margin)", float(orders_df["cm1"].mean()), "subtotal"),
        ("Rider Payout", -float(orders_df["rider_payout"].mean()), "negative"),
        ("Packaging", -float(orders_df["packaging_cost"].mean()), "negative"),
        ("Payment Gateway (1.6%)", -float(orders_df["payment_gateway_fee"].mean()), "negative"),
        ("CM2 (Order Contribution)", float(orders_df["cm2"].mean()), "subtotal"),
        ("Store Fixed Overhead", -float(orders_df["store_overhead_alloc"].mean()), "negative"),
        ("CM3 (Net Store Contribution)", float(orders_df["cm3"].mean()), "total"),
    ]
    df = pd.DataFrame(rows, columns=["stage", "amount_inr", "kind"])
    df["amount_inr"] = df["amount_inr"].round(2)
    return df


def compute_aov_breakeven_curve(orders_df: pd.DataFrame) -> pd.DataFrame:
    """Analyze CM1, CM2, CM3, and profitable order share across basket-size tiers."""
    bins = [0, 200, 350, 500, 700, 10_000]
    labels = ["< ₹200", "₹200–349", "₹350–499", "₹500–699", "₹700+"]
    df = orders_df.copy()
    df["aov_bucket"] = pd.cut(df["net_item_revenue"], bins=bins, labels=labels, right=False)

    agg = (
        df.groupby("aov_bucket", observed=False, as_index=False)
        .agg(
            orders=("order_id", "count"),
            avg_aov=("net_item_revenue", "mean"),
            avg_cm1=("cm1", "mean"),
            avg_cm2=("cm2", "mean"),
            avg_cm3=("cm3", "mean"),
            cm2_positive_pct=("cm2", lambda s: 100.0 * (s > 0).mean()),
            cm3_positive_pct=("cm3", lambda s: 100.0 * (s > 0).mean()),
        )
    )
    num_cols = ["avg_aov", "avg_cm1", "avg_cm2", "avg_cm3", "cm2_positive_pct", "cm3_positive_pct"]
    agg[num_cols] = agg[num_cols].round(2)
    return agg


def simulate_unit_economics(
    aov: float,
    gross_margin_pct: float,
    spoilage_pct: float,
    rider_payout: float,
    packaging_cost: float,
    free_delivery_threshold: float,
    delivery_fee: float,
    handling_fee: float,
    monthly_fixed_cost: float,
    monthly_orders: int,
) -> dict[str, float]:
    """Compute per-order and monthly dark-store P&L under simulated levers."""
    if aov < 0:
        raise ValueError("aov must be non-negative.")
    if not 0.0 <= gross_margin_pct <= 100.0:
        raise ValueError("gross_margin_pct must be between 0 and 100.")
    if not 0.0 <= spoilage_pct <= 100.0:
        raise ValueError("spoilage_pct must be between 0 and 100.")
    if any(
        val < 0
        for val in (
            rider_payout,
            packaging_cost,
            free_delivery_threshold,
            delivery_fee,
            handling_fee,
            monthly_fixed_cost,
        )
    ):
        raise ValueError("Cost and fee inputs must be non-negative.")
    if monthly_orders <= 0:
        raise ValueError("monthly_orders must be positive.")

    applied_delivery_fee = 0.0 if aov >= free_delivery_threshold else delivery_fee
    net_revenue = aov + applied_delivery_fee + handling_fee
    cogs = aov * (1.0 - gross_margin_pct / 100.0)
    spoilage = cogs * (spoilage_pct / 100.0)
    cm1 = net_revenue - cogs - spoilage
    pg_fee = net_revenue * PAYMENT_GATEWAY_RATE
    cm2 = cm1 - rider_payout - packaging_cost - pg_fee
    overhead_per_order = monthly_fixed_cost / monthly_orders
    cm3 = cm2 - overhead_per_order

    # Breakeven monthly orders needed to cover fixed rent + staff at current CM2
    breakeven_orders = (monthly_fixed_cost / cm2) if cm2 > 0 else float("inf")

    return {
        "applied_delivery_fee": round(applied_delivery_fee, 2),
        "net_revenue": round(net_revenue, 2),
        "cm1": round(cm1, 2),
        "cm2": round(cm2, 2),
        "overhead_per_order": round(overhead_per_order, 2),
        "cm3": round(cm3, 2),
        "monthly_cm2": round(cm2 * monthly_orders, 2),
        "monthly_cm3": round(cm3 * monthly_orders, 2),
        "breakeven_monthly_orders": round(breakeven_orders, 1) if np.isfinite(breakeven_orders) else float("inf"),
    }
