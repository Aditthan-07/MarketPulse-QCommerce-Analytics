"""Generate the MarketPulse executive 4-panel infographic dashboard."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from src.cohort_retention import compute_cohort_retention_ltv
from src.config import CHARTS_DIR
from src.loader import load_all_tables
from src.sla_bottlenecks import compute_sla_breakdown
from src.unit_economics import compute_aov_breakeven_curve, compute_order_waterfall
from src.viz_theme import CHANNEL_COLORS, PALETTE, apply_marketpulse_theme


def generate_executive_dashboard(output_path: Path | None = None) -> Path:
    """Render a 2x2 executive dashboard PNG summarizing core MarketPulse insights."""
    apply_marketpulse_theme()
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    out = output_path or (CHARTS_DIR / "marketpulse_executive_dashboard.png")

    tables = load_all_tables()
    orders_df = tables["orders"]
    customers_df = tables["customers"]

    waterfall_df = compute_order_waterfall(orders_df)
    aov_df = compute_aov_breakeven_curve(orders_df)
    sla_df = compute_sla_breakdown(orders_df)
    cohort_df = compute_cohort_retention_ltv(customers_df, orders_df)

    fig, axes = plt.subplots(2, 2, figsize=(15, 10), dpi=160)
    fig.suptitle(
        "MarketPulse — Quick-Commerce Unit Economics & Operations Overview (42,000 Orders)",
        fontsize=15,
        fontweight="bold",
        color=PALETTE["navy"],
        y=0.98,
    )

    # Panel 1: Per-order margin bridge (key stages)
    ax1 = axes[0, 0]
    key_stages = waterfall_df[
        waterfall_df["stage"].isin(
            [
                "Net Item Revenue (AOV)",
                "Net Revenue",
                "CM1 (Gross Margin)",
                "CM2 (Order Contribution)",
                "CM3 (Net Store Contribution)",
            ]
        )
    ]
    colors1 = [
        PALETTE["indigo"],
        PALETTE["sky"],
        PALETTE["teal"],
        PALETTE["emerald"] if key_stages["amount_inr"].iloc[3] >= 0 else PALETTE["rose"],
        PALETTE["emerald"] if key_stages["amount_inr"].iloc[4] >= 0 else PALETTE["rose"],
    ]
    bars1 = ax1.bar(range(len(key_stages)), key_stages["amount_inr"], color=colors1, width=0.58)
    ax1.axhline(0, color=PALETTE["slate"], linewidth=0.9)
    ax1.set_xticks(range(len(key_stages)))
    ax1.set_xticklabels(["AOV", "Net Rev", "CM1", "CM2", "CM3"], fontsize=9)
    ax1.set_ylabel("INR per Order (₹)")
    ax1.set_title("1. Per-Order Unit Economics Bridge")
    y_min, y_max = ax1.get_ylim()
    ax1.set_ylim(min(y_min, -60), y_max * 1.12)
    for bar, val in zip(bars1, key_stages["amount_inr"]):
        va = "bottom" if val >= 0 else "top"
        offset = 10 if val >= 0 else -10
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            val + offset,
            f"₹{val:.1f}",
            ha="center",
            va=va,
            fontsize=8.5,
            fontweight="bold",
        )

    # Panel 2: AOV Breakeven Curve
    ax2 = axes[0, 1]
    x2 = np.arange(len(aov_df))
    ax2.plot(x2, aov_df["avg_cm1"], marker="o", linewidth=2.2, color=PALETTE["teal"], label="CM1 (₹)")
    ax2.plot(x2, aov_df["avg_cm2"], marker="s", linewidth=2.4, color=PALETTE["indigo"], label="CM2 (₹)")
    ax2.plot(x2, aov_df["avg_cm3"], marker="^", linewidth=2.2, color=PALETTE["rose"], label="CM3 (₹)")
    ax2.axhline(0, color=PALETTE["slate"], linestyle="--", linewidth=1.0)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(aov_df["aov_bucket"].astype(str))
    ax2.set_ylabel("Contribution Margin per Order (₹)")
    ax2.set_title("2. Basket-Size (AOV) Breakeven Curve")
    ax2.legend(loc="upper left", fontsize=8.5)

    # Panel 3: SLA Decomposition by Weather (Peak Hours)
    ax3 = axes[1, 0]
    peak_sla = sla_df[sla_df["is_peak_hour"]].set_index("weather_condition").reindex(
        ["Clear", "Cloudy", "Rain", "Heavy Rain"]
    )
    x3 = np.arange(len(peak_sla))
    p1 = peak_sla["avg_pick_pack_min"].to_numpy()
    p2 = peak_sla["avg_rider_wait_min"].to_numpy()
    p3 = peak_sla["avg_transit_min"].to_numpy()
    ax3.bar(x3, p1, label="Pick & Pack", color=PALETTE["sky"], width=0.55)
    ax3.bar(x3, p2, bottom=p1, label="Rider Wait", color=PALETTE["amber"], width=0.55)
    ax3.bar(x3, p3, bottom=p1 + p2, label="Last-Mile Transit", color=PALETTE["rose"], width=0.55)
    ax3.axhline(12.0, color=PALETTE["navy"], linestyle="--", linewidth=1.3, label="12-min SLA Target")
    ax3.set_xticks(x3)
    ax3.set_xticklabels(peak_sla.index)
    ax3.set_ylabel("Average Minutes")
    ax3.set_title("3. Peak-Hour SLA Bottlenecks by Weather")
    ax3.legend(loc="upper left", fontsize=8)

    # Panel 4: Cohort Retention by Acquisition Channel
    ax4 = axes[1, 1]
    for channel, grp in cohort_df.groupby("acquisition_channel"):
        grp = grp.sort_values("month_number")
        ax4.plot(
            grp["month_number"],
            grp["retention_pct"],
            marker="o",
            linewidth=2.2,
            color=CHANNEL_COLORS.get(channel, PALETTE["slate"]),
            label=channel,
        )
    ax4.set_xlabel("Months Since First Order")
    ax4.set_ylabel("Active User Retention (%)")
    ax4.set_title("4. Cohort Retention Decay by Acquisition Channel")
    ax4.legend(loc="upper right", fontsize=8)

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(out, dpi=160)
    plt.close(fig)
    return out


if __name__ == "__main__":
    saved = generate_executive_dashboard()
    print(f"Saved executive dashboard to: {saved}")
