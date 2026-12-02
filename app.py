"""Interactive Streamlit executive dashboard and unit-economics simulator."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.cohort_retention import compute_channel_payback_summary, compute_cohort_retention_ltv
from src.experiments import evaluate_ab_experiment, summarize_ab_experiment
from src.loader import load_all_tables
from src.sku_spoilage import compute_category_spoilage
from src.sla_bottlenecks import compute_city_sla_summary, compute_sla_breakdown
from src.unit_economics import (
    compute_aov_breakeven_curve,
    compute_order_waterfall,
    compute_store_pnl,
    simulate_unit_economics,
)

st.set_page_config(
    page_title="MarketPulse | Quick-Commerce Unit Economics",
    page_icon="📦",
    layout="wide",
)


@st.cache_data
def get_data() -> dict[str, pd.DataFrame]:
    return load_all_tables()


def main() -> None:
    st.title("MarketPulse — Quick-Commerce Unit Economics & Dark-Store Analytics")
    st.caption(
        "42,000 orders · 18 dark stores · 5 Indian cities · DuckDB + Python parity-verified analytics"
    )

    tables = get_data()
    orders_df = tables["orders"]
    stores_df = tables["dark_stores"]
    customers_df = tables["customers"]
    items_df = tables["order_items"]
    skus_df = tables["skus"]
    inv_df = tables["store_inventory_daily"]
    ab_df = tables["ab_experiments"]

    tabs = st.tabs(
        [
            "Executive Overview",
            "What-If Unit Economics Simulator",
            "SLA & Weather Bottlenecks",
            "Cohort LTV & CAC Payback",
            "Spoilage & A/B Experiment",
        ]
    )

    with tabs[0]:
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Total Orders", f"{len(orders_df):,}")
        c2.metric("Avg Basket (AOV)", f"₹{orders_df['net_item_revenue'].mean():.1f}")
        c3.metric("Avg CM2 / Order", f"₹{orders_df['cm2'].mean():.1f}")
        c4.metric("Avg CM3 / Order", f"₹{orders_df['cm3'].mean():.1f}")
        c5.metric("SLA Breach Rate (>12m)", f"{100.0 * orders_df['sla_breached'].mean():.1f}%")

        col_l, col_r = st.columns(2)
        with col_l:
            wf = compute_order_waterfall(orders_df)
            fig_wf = px.bar(
                wf,
                x="stage",
                y="amount_inr",
                color="kind",
                title="Per-Order Contribution Margin Bridge (₹)",
                color_discrete_map={
                    "positive": "#0284C7",
                    "negative": "#E11D48",
                    "subtotal": "#4F46E5",
                    "total": "#10B981",
                },
            )
            fig_wf.update_layout(xaxis_tickangle=-35, showlegend=False)
            st.plotly_chart(fig_wf, use_container_width=True)

        with col_r:
            curve = compute_aov_breakeven_curve(orders_df)
            fig_aov = go.Figure()
            fig_aov.add_trace(go.Scatter(x=curve["aov_bucket"].astype(str), y=curve["avg_cm1"], name="CM1 (₹)", mode="lines+markers"))
            fig_aov.add_trace(go.Scatter(x=curve["aov_bucket"].astype(str), y=curve["avg_cm2"], name="CM2 (₹)", mode="lines+markers"))
            fig_aov.add_trace(go.Scatter(x=curve["aov_bucket"].astype(str), y=curve["avg_cm3"], name="CM3 (₹)", mode="lines+markers"))
            fig_aov.add_hline(y=0, line_dash="dash", line_color="#64748B")
            fig_aov.update_layout(title="AOV Breakeven Curve Across Basket Tiers", yaxis_title="INR per Order")
            st.plotly_chart(fig_aov, use_container_width=True)

        st.subheader("Store-Level P&L Leaderboard")
        pnl_df = compute_store_pnl(orders_df, stores_df)
        st.dataframe(pnl_df, use_container_width=True, hide_index=True)

    with tabs[1]:
        st.subheader("Dark-Store Unit Economics Simulator")
        left, right = st.columns([1, 1.4])
        with left:
            aov = st.slider("Average Order Value (₹)", 200, 950, 520, step=10)
            gm_pct = st.slider("Gross Margin (%)", 14.0, 35.0, 24.0, step=0.5)
            spoil_pct = st.slider("Perishable Spoilage (% of COGS)", 0.5, 6.0, 2.0, step=0.25)
            rider = st.slider("Rider Payout per Order (₹)", 30, 80, 50, step=1)
            threshold = st.slider("Free-Delivery Threshold (₹)", 99, 499, 199, step=25)
            deliv_fee = st.slider("Delivery Fee Below Threshold (₹)", 15, 49, 29, step=2)
            fixed_cost = st.slider("Monthly Store Fixed Cost (₹ Lakhs)", 2.0, 7.0, 4.2, step=0.2) * 100_000
            monthly_orders = st.slider("Monthly Orders per Store", 1000, 12000, 4500, step=250)

        sim = simulate_unit_economics(
            aov=aov,
            gross_margin_pct=gm_pct,
            spoilage_pct=spoil_pct,
            rider_payout=rider,
            packaging_cost=8.0,
            free_delivery_threshold=threshold,
            delivery_fee=deliv_fee,
            handling_fee=7.0,
            monthly_fixed_cost=fixed_cost,
            monthly_orders=monthly_orders,
        )

        with right:
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Applied Delivery Fee", f"₹{sim['applied_delivery_fee']:.0f}")
            m2.metric("CM1 / Order", f"₹{sim['cm1']:.1f}")
            m3.metric("CM2 / Order", f"₹{sim['cm2']:.1f}")
            m4.metric("CM3 / Order", f"₹{sim['cm3']:.1f}")

            m5, m6 = st.columns(2)
            m5.metric("Monthly Store CM3", f"₹{sim['monthly_cm3']:,.0f}")
            be = sim["breakeven_monthly_orders"]
            m6.metric("Breakeven Monthly Orders", f"{be:,.0f}" if be != float("inf") else "Unprofitable at CM2")

    with tabs[2]:
        sla_df = compute_sla_breakdown(orders_df)
        fig_sla = px.bar(
            sla_df,
            x="weather_condition",
            y=["avg_pick_pack_min", "avg_rider_wait_min", "avg_transit_min"],
            facet_col="is_peak_hour",
            title="Delivery Time Stage Breakdown by Weather & Peak Hour",
            labels={"value": "Minutes", "variable": "Stage"},
        )
        fig_sla.add_hline(y=12.0, line_dash="dash", line_color="#0F172A")
        st.plotly_chart(fig_sla, use_container_width=True)
        st.dataframe(compute_city_sla_summary(orders_df, stores_df), use_container_width=True, hide_index=True)

    with tabs[3]:
        cohort_df = compute_cohort_retention_ltv(customers_df, orders_df)
        payback_df = compute_channel_payback_summary(cohort_df)
        c_l, c_r = st.columns(2)
        with c_l:
            fig_ret = px.line(
                cohort_df,
                x="month_number",
                y="retention_pct",
                color="acquisition_channel",
                markers=True,
                title="Cohort Retention Curves by Acquisition Channel",
            )
            st.plotly_chart(fig_ret, use_container_width=True)
        with c_r:
            fig_ltv = px.line(
                cohort_df,
                x="month_number",
                y="ltv_to_cac_ratio",
                color="acquisition_channel",
                markers=True,
                title="Cumulative CM2 LTV : CAC Payback Trajectory",
            )
            fig_ltv.add_hline(y=1.0, line_dash="dash", line_color="#0F172A")
            st.plotly_chart(fig_ltv, use_container_width=True)
        st.dataframe(payback_df, use_container_width=True, hide_index=True)

    with tabs[4]:
        cat_df = compute_category_spoilage(items_df, skus_df, inv_df)
        st.subheader("Category Margin vs. Spoilage Write-Off")
        st.dataframe(cat_df, use_container_width=True, hide_index=True)

        st.subheader("Pricing A/B Experiment: Free Delivery ₹199 vs ₹299")
        ab_res = evaluate_ab_experiment(ab_df)
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("SRM Check", "PASSED" if ab_res.srm_passed else "FAILED", f"p={ab_res.srm_p_value}")
        k2.metric("Conversion Lift", f"{ab_res.conv_lift_pct_pts:+.2f} pts", f"p={ab_res.conv_p_value:.4f}")
        k3.metric("Converted AOV Lift", f"₹{ab_res.aov_lift_inr:+.2f}", f"p={ab_res.aov_p_value:.4f}")
        k4.metric(
            "Net CM2 / Session Lift",
            f"₹{ab_res.cm2_session_lift_inr:+.2f}",
            f"95% CI [{ab_res.cm2_session_ci_low}, {ab_res.cm2_session_ci_high}]",
        )
        st.dataframe(summarize_ab_experiment(ab_df), use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
