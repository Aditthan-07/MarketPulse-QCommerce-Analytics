"""Unit tests for unit_economics, sla_bottlenecks, cohort_retention, and sku_spoilage."""

from __future__ import annotations

import math

import pytest

from src.cohort_retention import compute_channel_payback_summary, compute_cohort_retention_ltv
from src.sku_spoilage import compute_abc_xyz_matrix, compute_category_spoilage
from src.sla_bottlenecks import compute_city_sla_summary, compute_sla_breakdown
from src.unit_economics import (
    compute_aov_breakeven_curve,
    compute_order_waterfall,
    compute_store_pnl,
    simulate_unit_economics,
)


def test_order_waterfall_and_breakeven_monotonicity(mini_warehouse: dict[str, object]) -> None:
    tables = mini_warehouse["tables"]
    orders_df = tables["orders"]
    stores_df = tables["dark_stores"]

    pnl = compute_store_pnl(orders_df, stores_df)
    assert len(pnl) == 18
    assert pnl["total_orders"].sum() == len(orders_df)

    wf = compute_order_waterfall(orders_df)
    assert "CM3 (Net Store Contribution)" in wf["stage"].values

    curve = compute_aov_breakeven_curve(orders_df)
    # Higher AOV buckets must produce strictly higher average CM2 than the smallest bucket
    assert curve["avg_cm2"].iloc[-1] > curve["avg_cm2"].iloc[0]


def test_simulator_operating_leverage() -> None:
    low_vol = simulate_unit_economics(
        aov=520,
        gross_margin_pct=24.0,
        spoilage_pct=2.0,
        rider_payout=50.0,
        packaging_cost=8.0,
        free_delivery_threshold=199.0,
        delivery_fee=29.0,
        handling_fee=7.0,
        monthly_fixed_cost=400_000,
        monthly_orders=2000,
    )
    high_vol = simulate_unit_economics(
        aov=520,
        gross_margin_pct=24.0,
        spoilage_pct=2.0,
        rider_payout=50.0,
        packaging_cost=8.0,
        free_delivery_threshold=199.0,
        delivery_fee=29.0,
        handling_fee=7.0,
        monthly_fixed_cost=400_000,
        monthly_orders=6500,
    )
    assert high_vol["cm3"] > low_vol["cm3"]
    assert high_vol["applied_delivery_fee"] == 0.0
    assert math.isfinite(high_vol["breakeven_monthly_orders"])


def test_sla_weather_and_city_summary(mini_warehouse: dict[str, object]) -> None:
    tables = mini_warehouse["tables"]
    sla_df = compute_sla_breakdown(tables["orders"])
    clear_peak = sla_df[(sla_df["weather_condition"] == "Clear") & (sla_df["is_peak_hour"])]["avg_total_delivery_min"].mean()
    heavy_rain = sla_df[sla_df["weather_condition"] == "Heavy Rain"]["avg_total_delivery_min"].mean()
    assert heavy_rain > clear_peak

    city_sla = compute_city_sla_summary(tables["orders"], tables["dark_stores"])
    assert len(city_sla) == 5


def test_cohort_retention_and_sku_matrix(mini_warehouse: dict[str, object]) -> None:
    tables = mini_warehouse["tables"]
    cohort_df = compute_cohort_retention_ltv(tables["customers"], tables["orders"])
    summary = compute_channel_payback_summary(cohort_df)
    assert len(summary) == 4
    # Organic retention at M3 should exceed Deep-Discount Coupon retention
    org_m3 = summary.loc[summary["acquisition_channel"] == "Organic", "m3_retention_pct"].iloc[0]
    coup_m3 = summary.loc[summary["acquisition_channel"] == "Deep-Discount Coupon", "m3_retention_pct"].iloc[0]
    assert org_m3 >= coup_m3

    cat_df = compute_category_spoilage(tables["order_items"], tables["skus"], tables["store_inventory_daily"])
    assert len(cat_df) == 6
    abc_df = compute_abc_xyz_matrix(tables["order_items"], tables["skus"], tables["orders"])
    assert set(abc_df["abc_class"]).issubset({"A", "B", "C"})
    assert set(abc_df["xyz_class"]).issubset({"X", "Y", "Z"})


def test_simulator_input_validation_and_fee_threshold() -> None:
    below_threshold = simulate_unit_economics(
        aov=150,
        gross_margin_pct=24.0,
        spoilage_pct=2.0,
        rider_payout=50.0,
        packaging_cost=8.0,
        free_delivery_threshold=199.0,
        delivery_fee=29.0,
        handling_fee=7.0,
        monthly_fixed_cost=400_000,
        monthly_orders=2000,
    )
    assert below_threshold["applied_delivery_fee"] == 29.0

    with pytest.raises(ValueError, match="monthly_orders"):
        simulate_unit_economics(
            aov=300,
            gross_margin_pct=24.0,
            spoilage_pct=2.0,
            rider_payout=50.0,
            packaging_cost=8.0,
            free_delivery_threshold=199.0,
            delivery_fee=29.0,
            handling_fee=7.0,
            monthly_fixed_cost=400_000,
            monthly_orders=0,
        )

    with pytest.raises(ValueError, match="gross_margin_pct"):
        simulate_unit_economics(
            aov=300,
            gross_margin_pct=120.0,
            spoilage_pct=2.0,
            rider_payout=50.0,
            packaging_cost=8.0,
            free_delivery_threshold=199.0,
            delivery_fee=29.0,
            handling_fee=7.0,
            monthly_fixed_cost=400_000,
            monthly_orders=2000,
        )
