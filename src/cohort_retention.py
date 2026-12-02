"""Monthly cohort retention, cumulative LTV (CM2), and CAC payback analysis."""

from __future__ import annotations

import numpy as np
import pandas as pd


def compute_cohort_retention_ltv(
    customers_df: pd.DataFrame,
    orders_df: pd.DataFrame,
    max_month: int = 9,
) -> pd.DataFrame:
    """Compute retention and cumulative CM2 LTV matching sql/02_cohort_retention_ltv.sql."""
    merged = orders_df.merge(
        customers_df[["customer_id", "acquisition_channel", "cohort_month", "cac_inr"]],
        on="customer_id",
        how="inner",
    )

    ord_y = merged["order_month"].str.slice(0, 4).astype(int)
    ord_m = merged["order_month"].str.slice(5, 7).astype(int)
    coh_y = merged["cohort_month"].str.slice(0, 4).astype(int)
    coh_m = merged["cohort_month"].str.slice(5, 7).astype(int)
    merged["month_number"] = (ord_y - coh_y) * 12 + (ord_m - coh_m)

    merged = merged[(merged["month_number"] >= 0) & (merged["month_number"] <= max_month)]

    cust_month = (
        merged.groupby(["acquisition_channel", "month_number", "customer_id"], as_index=False)
        .agg(monthly_cm2=("cm2", "sum"))
    )

    cohort_sizes = (
        customers_df.groupby("acquisition_channel", as_index=False)
        .agg(cohort_customers=("customer_id", "count"), avg_cac_inr=("cac_inr", "mean"))
    )
    cohort_sizes["avg_cac_inr"] = cohort_sizes["avg_cac_inr"].round(2)

    agg = (
        cust_month.groupby(["acquisition_channel", "month_number"], as_index=False)
        .agg(
            active_customers=("customer_id", "nunique"),
            total_monthly_cm2=("monthly_cm2", "sum"),
        )
        .merge(cohort_sizes, on="acquisition_channel", how="left")
    )

    agg["retention_pct"] = (100.0 * agg["active_customers"] / agg["cohort_customers"]).round(2)
    agg["avg_cm2_per_acquired_user"] = (agg["total_monthly_cm2"] / agg["cohort_customers"]).round(2)
    agg = agg.sort_values(["acquisition_channel", "month_number"]).reset_index(drop=True)
    agg["cumulative_ltv_cm2"] = (
        agg.groupby("acquisition_channel")["avg_cm2_per_acquired_user"].cumsum().round(2)
    )
    agg["ltv_to_cac_ratio"] = (agg["cumulative_ltv_cm2"] / agg["avg_cac_inr"]).round(2)

    cols = [
        "acquisition_channel",
        "month_number",
        "cohort_customers",
        "avg_cac_inr",
        "active_customers",
        "retention_pct",
        "avg_cm2_per_acquired_user",
        "cumulative_ltv_cm2",
        "ltv_to_cac_ratio",
    ]
    return agg[cols]


def compute_channel_payback_summary(cohort_df: pd.DataFrame) -> pd.DataFrame:
    """Summarize Month-3/Month-6 retention, 9M LTV, CAC, and payback month by channel."""
    rows = []
    for channel, grp in cohort_df.groupby("acquisition_channel"):
        grp = grp.sort_values("month_number")
        cac = float(grp["avg_cac_inr"].iloc[0])
        m3 = grp.loc[grp["month_number"] == 3, "retention_pct"]
        m6 = grp.loc[grp["month_number"] == 6, "retention_pct"]
        ltv_max = float(grp["cumulative_ltv_cm2"].max())
        paid = grp[grp["cumulative_ltv_cm2"] >= cac]
        payback_month = int(paid["month_number"].iloc[0]) if not paid.empty else np.nan
        rows.append(
            {
                "acquisition_channel": channel,
                "cohort_customers": int(grp["cohort_customers"].iloc[0]),
                "avg_cac_inr": round(cac, 2),
                "m3_retention_pct": round(float(m3.iloc[0]), 2) if not m3.empty else 0.0,
                "m6_retention_pct": round(float(m6.iloc[0]), 2) if not m6.empty else 0.0,
                "cumulative_ltv_9m_inr": round(ltv_max, 2),
                "ltv_cac_ratio": round(ltv_max / cac, 2) if cac > 0 else 0.0,
                "payback_month": payback_month,
            }
        )
    return pd.DataFrame(rows).sort_values("ltv_cac_ratio", ascending=False).reset_index(drop=True)
