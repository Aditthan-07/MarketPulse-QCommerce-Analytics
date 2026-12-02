"""Schema, referential integrity, SLA, and accounting invariant validators."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.config import SLA_TARGET_MIN


@dataclass(frozen=True)
class ValidationReport:
    """Summary of validation checks across all MarketPulse tables."""

    passed: bool
    checks_run: int
    errors: list[str]


def validate_all_tables(
    stores_df: pd.DataFrame,
    skus_df: pd.DataFrame,
    customers_df: pd.DataFrame,
    orders_df: pd.DataFrame,
    items_df: pd.DataFrame,
    inventory_df: pd.DataFrame,
    ab_df: pd.DataFrame,
    tol: float = 0.05,
) -> ValidationReport:
    """Verify exact accounting, SLA timing, stock, and foreign-key invariants."""
    errors: list[str] = []
    checks = 0

    def check(condition: bool, message: str) -> None:
        nonlocal checks
        checks += 1
        if not condition:
            errors.append(message)

    # 1. Non-empty tables and unique primary keys
    check(len(stores_df) == 18, f"Expected 18 dark stores, got {len(stores_df)}")
    check(stores_df["store_id"].is_unique, "Duplicate store_id values")
    check(skus_df["sku_id"].is_unique, "Duplicate sku_id values")
    check(customers_df["customer_id"].is_unique, "Duplicate customer_id values")
    check(orders_df["order_id"].is_unique, "Duplicate order_id values")
    check(ab_df["session_id"].is_unique, "Duplicate session_id values")

    # 2. Foreign-key referential integrity
    check(set(orders_df["store_id"]).issubset(set(stores_df["store_id"])), "Orphan store_id in orders")
    check(set(orders_df["customer_id"]).issubset(set(customers_df["customer_id"])), "Orphan customer_id in orders")
    check(set(items_df["order_id"]).issubset(set(orders_df["order_id"])), "Orphan order_id in order_items")
    check(set(items_df["sku_id"]).issubset(set(skus_df["sku_id"])), "Orphan sku_id in order_items")
    check(set(inventory_df["store_id"]).issubset(set(stores_df["store_id"])), "Orphan store_id in inventory")

    # 3. Order-level accounting invariants
    net_item_diff = np.abs(
        orders_df["net_item_revenue"] - (orders_df["gmv_mrp"] - orders_df["item_discount"])
    ).max()
    check(net_item_diff <= tol, f"net_item_revenue mismatch max={net_item_diff:.4f}")

    net_rev_diff = np.abs(
        orders_df["net_revenue"]
        - (
            orders_df["net_item_revenue"]
            + orders_df["delivery_fee"]
            + orders_df["rain_surge_fee"]
            + orders_df["handling_fee"]
        )
    ).max()
    check(net_rev_diff <= tol, f"net_revenue mismatch max={net_rev_diff:.4f}")

    cm1_diff = np.abs(
        orders_df["cm1"] - (orders_df["net_revenue"] - orders_df["cogs"] - orders_df["spoilage_alloc"])
    ).max()
    check(cm1_diff <= tol, f"CM1 mismatch max={cm1_diff:.4f}")

    cm2_diff = np.abs(
        orders_df["cm2"]
        - (
            orders_df["cm1"]
            - orders_df["rider_payout"]
            - orders_df["packaging_cost"]
            - orders_df["payment_gateway_fee"]
        )
    ).max()
    check(cm2_diff <= tol, f"CM2 mismatch max={cm2_diff:.4f}")

    cm3_diff = np.abs(
        orders_df["cm3"] - (orders_df["cm2"] - orders_df["store_overhead_alloc"])
    ).max()
    check(cm3_diff <= tol, f"CM3 mismatch max={cm3_diff:.4f}")

    # 4. Line-item aggregation parity with order headers
    item_sums = items_df.groupby("order_id", as_index=False)[
        ["line_mrp", "line_discount", "line_cogs", "line_spoilage_alloc"]
    ].sum()
    merged = orders_df[["order_id", "gmv_mrp", "item_discount", "cogs", "spoilage_alloc"]].merge(
        item_sums, on="order_id", how="inner"
    )
    check(len(merged) == len(orders_df), "Orders missing line items")
    header_diff = np.abs(merged["gmv_mrp"] - merged["line_mrp"]).max()
    check(header_diff <= tol, f"Order vs line_mrp sum mismatch max={header_diff:.4f}")

    # 5. SLA decomposition invariants
    sla_diff = np.abs(
        orders_df["total_delivery_min"]
        - (orders_df["pick_pack_min"] + orders_df["rider_wait_min"] + orders_df["transit_min"])
    ).max()
    check(sla_diff <= tol, f"SLA sum mismatch max={sla_diff:.4f}")

    breach_match = (orders_df["sla_breached"] == (orders_df["total_delivery_min"] > SLA_TARGET_MIN)).all()
    check(bool(breach_match), "sla_breached flag inconsistent with total_delivery_min")

    # 6. Inventory non-negativity & conservation
    check((inventory_df["opening_units"] >= inventory_df["sold_units"] + inventory_df["spoiled_units"]).all(),
          "Inventory opening_units < sold + spoiled")
    check((inventory_df["spoilage_loss_inr"] >= 0).all(), "Negative spoilage_loss_inr")

    # 7. Experiment invariants (abandoned sessions have zero revenue)
    abandoned = ab_df[~ab_df["converted"]]
    check((abandoned["net_item_revenue"] == 0).all() and (abandoned["cm2_inr"] == 0).all(),
          "Abandoned sessions must have zero revenue and CM2")

    return ValidationReport(passed=len(errors) == 0, checks_run=checks, errors=errors)
