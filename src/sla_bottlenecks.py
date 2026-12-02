"""Stage-wise delivery SLA decomposition and weather/peak-load bottleneck analysis."""

from __future__ import annotations

import pandas as pd


def compute_sla_breakdown(orders_df: pd.DataFrame) -> pd.DataFrame:
    """Compute SLA stage metrics matching sql/03_sla_bottlenecks.sql."""
    grouped = (
        orders_df.groupby(["weather_condition", "is_peak_hour"], as_index=False)
        .agg(
            total_orders=("order_id", "count"),
            avg_pick_pack_min=("pick_pack_min", "mean"),
            avg_rider_wait_min=("rider_wait_min", "mean"),
            avg_transit_min=("transit_min", "mean"),
            avg_total_delivery_min=("total_delivery_min", "mean"),
            p90_delivery_min=("total_delivery_min", lambda s: s.quantile(0.90)),
            sla_breach_pct=("sla_breached", lambda s: 100.0 * s.astype(float).mean()),
        )
    )
    round_cols = [
        "avg_pick_pack_min",
        "avg_rider_wait_min",
        "avg_transit_min",
        "avg_total_delivery_min",
        "p90_delivery_min",
        "sla_breach_pct",
    ]
    grouped[round_cols] = grouped[round_cols].round(2)
    return grouped.sort_values("avg_total_delivery_min", ascending=False).reset_index(drop=True)


def compute_city_sla_summary(orders_df: pd.DataFrame, stores_df: pd.DataFrame) -> pd.DataFrame:
    """Summarize SLA performance and delay stage composition per city."""
    merged = orders_df.merge(stores_df[["store_id", "city", "city_tier"]], on="store_id", how="left")
    summary = (
        merged.groupby(["city", "city_tier"], as_index=False)
        .agg(
            orders=("order_id", "count"),
            avg_pick_pack_min=("pick_pack_min", "mean"),
            avg_rider_wait_min=("rider_wait_min", "mean"),
            avg_transit_min=("transit_min", "mean"),
            avg_total_min=("total_delivery_min", "mean"),
            p90_min=("total_delivery_min", lambda s: s.quantile(0.90)),
            sla_breach_pct=("sla_breached", lambda s: 100.0 * s.astype(float).mean()),
            rain_order_share_pct=("weather_condition", lambda s: 100.0 * s.isin(["Rain", "Heavy Rain"]).mean()),
        )
    )
    num_cols = [
        "avg_pick_pack_min",
        "avg_rider_wait_min",
        "avg_transit_min",
        "avg_total_min",
        "p90_min",
        "sla_breach_pct",
        "rain_order_share_pct",
    ]
    summary[num_cols] = summary[num_cols].round(2)
    return summary.sort_values("sla_breach_pct", ascending=False).reset_index(drop=True)
