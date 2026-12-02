"""Generate the 6 structured MarketPulse research notebooks."""

from __future__ import annotations

import nbformat as nbf
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

from src.config import NOTEBOOKS_DIR


def _save_nb(filename: str, cells: list) -> None:
    NOTEBOOKS_DIR.mkdir(parents=True, exist_ok=True)
    nb = new_notebook(cells=cells)
    nb.metadata["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }
    nbf.write(nb, NOTEBOOKS_DIR / filename)


def build_notebooks() -> None:
    # 01: Network & Store Economics
    _save_nb(
        "01_network_and_store_economics.ipynb",
        [
            new_markdown_cell(
                "# 01 — Network Baseline & Dark-Store Operating Leverage\n\n"
                "Evaluates store-level order volume, AOV, and CM1/CM2/CM3 margins across 18 dark stores in Bengaluru, Mumbai, Delhi-NCR, Chennai, and Coimbatore."
            ),
            new_code_cell(
                "import matplotlib.pyplot as plt\n"
                "import seaborn as sns\n"
                "from src.config import CHARTS_DIR\n"
                "from src.loader import load_all_tables, run_sql_file\n"
                "from src.viz_theme import PALETTE, apply_marketpulse_theme\n\n"
                "apply_marketpulse_theme()\n"
                "CHARTS_DIR.mkdir(parents=True, exist_ok=True)\n"
                "pnl_df = run_sql_file('01_store_pnl_waterfall.sql')\n"
                "pnl_df.head(10)"
            ),
            new_code_cell(
                "city_summary = (\n"
                "    pnl_df.groupby(['city', 'city_tier'], as_index=False)\n"
                "    .agg(stores=('store_id', 'count'), orders=('total_orders', 'sum'),\n"
                "         avg_aov=('avg_aov', 'mean'), avg_cm2=('avg_cm2', 'mean'),\n"
                "         avg_cm3=('avg_cm3', 'mean'), total_cm3_inr=('total_cm3_inr', 'sum'))\n"
                "    .round(2)\n"
                ")\n"
                "city_summary"
            ),
            new_code_cell(
                "fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))\n"
                "sns.scatterplot(data=pnl_df, x='total_orders', y='avg_cm3', hue='city_tier', s=110, ax=ax1, palette={'Tier-1': PALETTE['indigo'], 'Tier-2': PALETTE['emerald']})\n"
                "ax1.axhline(0, color=PALETTE['rose'], linestyle='--', linewidth=1.1)\n"
                "ax1.set_title('Dark-Store Operating Leverage: Orders vs CM3/Order')\n"
                "ax1.set_xlabel('12-Month Orders per Store')\n"
                "ax1.set_ylabel('Average CM3 per Order (₹)')\n\n"
                "city_sorted = city_summary.sort_values('avg_cm3', ascending=True)\n"
                "colors = [PALETTE['emerald'] if v >= 0 else PALETTE['rose'] for v in city_sorted['avg_cm3']]\n"
                "ax2.barh(city_sorted['city'], city_sorted['avg_cm3'], color=colors)\n"
                "ax2.axvline(0, color=PALETTE['slate'], linewidth=1.0)\n"
                "ax2.set_title('Average CM3 per Order by City')\n"
                "ax2.set_xlabel('CM3 per Order (₹)')\n"
                "plt.tight_layout()\n"
                "fig.savefig(CHARTS_DIR / '01_network_store_economics.png', dpi=150)\n"
                "plt.show()"
            ),
        ],
    )

    # 02: Order Margin Waterfall & AOV Breakeven
    _save_nb(
        "02_order_margin_waterfall.ipynb",
        [
            new_markdown_cell(
                "# 02 — Per-Order Contribution Margin Waterfall & AOV Breakeven\n\n"
                "Decomposes an average quick-commerce basket from GMV (MRP) down to CM3 and isolates the exact basket value where variable unit economics turn positive."
            ),
            new_code_cell(
                "import matplotlib.pyplot as plt\n"
                "import numpy as np\n"
                "from src.config import CHARTS_DIR\n"
                "from src.loader import load_table\n"
                "from src.unit_economics import compute_aov_breakeven_curve, compute_order_waterfall\n"
                "from src.viz_theme import PALETTE, apply_marketpulse_theme\n\n"
                "apply_marketpulse_theme()\n"
                "orders_df = load_table('orders')\n"
                "wf = compute_order_waterfall(orders_df)\n"
                "wf"
            ),
            new_code_cell(
                "aov_curve = compute_aov_breakeven_curve(orders_df)\n"
                "aov_curve"
            ),
            new_code_cell(
                "fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))\n"
                "x = np.arange(len(aov_curve))\n"
                "ax1.plot(x, aov_curve['avg_cm1'], marker='o', linewidth=2.2, color=PALETTE['teal'], label='CM1')\n"
                "ax1.plot(x, aov_curve['avg_cm2'], marker='s', linewidth=2.4, color=PALETTE['indigo'], label='CM2')\n"
                "ax1.plot(x, aov_curve['avg_cm3'], marker='^', linewidth=2.2, color=PALETTE['rose'], label='CM3')\n"
                "ax1.axhline(0, color=PALETTE['slate'], linestyle='--')\n"
                "ax1.set_xticks(x)\n"
                "ax1.set_xticklabels(aov_curve['aov_bucket'].astype(str))\n"
                "ax1.set_title('Unit Economics Across Basket-Size Tiers')\n"
                "ax1.set_ylabel('Margin per Order (₹)')\n"
                "ax1.legend()\n\n"
                "ax2.bar(x, aov_curve['cm2_positive_pct'], color=PALETTE['emerald'], width=0.55)\n"
                "ax2.set_xticks(x)\n"
                "ax2.set_xticklabels(aov_curve['aov_bucket'].astype(str))\n"
                "ax2.set_ylim(0, 105)\n"
                "ax2.set_title('Share of CM2-Profitable Orders by Basket Tier')\n"
                "ax2.set_ylabel('CM2 > 0 Orders (%)')\n"
                "plt.tight_layout()\n"
                "fig.savefig(CHARTS_DIR / '02_order_margin_waterfall.png', dpi=150)\n"
                "plt.show()"
            ),
        ],
    )

    # 03: SLA & Rider Bottlenecks
    _save_nb(
        "03_sla_and_rider_bottlenecks.ipynb",
        [
            new_markdown_cell(
                "# 03 — Last-Mile SLA Decomposition & Weather/Peak Bottlenecks\n\n"
                "Breaks down delivery latency into dark-store picking (`pick_pack_min`), rider dispatch (`rider_wait_min`), and road travel (`transit_min`) against the 12-minute SLA target."
            ),
            new_code_cell(
                "import matplotlib.pyplot as plt\n"
                "import numpy as np\n"
                "from src.config import CHARTS_DIR\n"
                "from src.loader import load_all_tables, run_sql_file\n"
                "from src.sla_bottlenecks import compute_city_sla_summary\n"
                "from src.viz_theme import PALETTE, apply_marketpulse_theme\n\n"
                "apply_marketpulse_theme()\n"
                "sla_df = run_sql_file('03_sla_bottlenecks.sql')\n"
                "sla_df"
            ),
            new_code_cell(
                "tables = load_all_tables()\n"
                "city_sla = compute_city_sla_summary(tables['orders'], tables['dark_stores'])\n"
                "city_sla"
            ),
            new_code_cell(
                "peak = sla_df[sla_df['is_peak_hour']].set_index('weather_condition').reindex(['Clear', 'Cloudy', 'Rain', 'Heavy Rain'])\n"
                "off_peak = sla_df[~sla_df['is_peak_hour']].set_index('weather_condition').reindex(['Clear', 'Cloudy', 'Rain', 'Heavy Rain'])\n"
                "fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))\n"
                "x = np.arange(len(peak))\n"
                "ax1.bar(x, peak['avg_pick_pack_min'], label='Pick & Pack', color=PALETTE['sky'])\n"
                "ax1.bar(x, peak['avg_rider_wait_min'], bottom=peak['avg_pick_pack_min'], label='Rider Wait', color=PALETTE['amber'])\n"
                "ax1.bar(x, peak['avg_transit_min'], bottom=peak['avg_pick_pack_min'] + peak['avg_rider_wait_min'], label='Transit', color=PALETTE['rose'])\n"
                "ax1.axhline(12.0, color=PALETTE['navy'], linestyle='--', label='12-min SLA')\n"
                "ax1.set_xticks(x)\n"
                "ax1.set_xticklabels(peak.index)\n"
                "ax1.set_title('Peak-Hour Delivery Stage Breakdown')\n"
                "ax1.set_ylabel('Minutes')\n"
                "ax1.legend()\n\n"
                "w = 0.35\n"
                "ax2.bar(x - w/2, off_peak['sla_breach_pct'], width=w, label='Off-Peak', color=PALETTE['teal'])\n"
                "ax2.bar(x + w/2, peak['sla_breach_pct'], width=w, label='Peak Hours', color=PALETTE['rose'])\n"
                "ax2.set_xticks(x)\n"
                "ax2.set_xticklabels(peak.index)\n"
                "ax2.set_title('SLA Breach Rate (>12 min): Peak vs Off-Peak')\n"
                "ax2.set_ylabel('Breach Rate (%)')\n"
                "ax2.legend()\n"
                "plt.tight_layout()\n"
                "fig.savefig(CHARTS_DIR / '03_sla_bottlenecks.png', dpi=150)\n"
                "plt.show()"
            ),
        ],
    )

    # 04: Cohort LTV & CAC Payback
    _save_nb(
        "04_cohort_ltv_and_payback.ipynb",
        [
            new_markdown_cell(
                "# 04 — Cohort Retention Curves & LTV / CAC Payback by Channel\n\n"
                "Compares customer retention decay and cumulative CM2 LTV against acquisition cost across Organic, Referral, Performance Ads, and Deep-Discount Coupon cohorts."
            ),
            new_code_cell(
                "import matplotlib.pyplot as plt\n"
                "from src.cohort_retention import compute_channel_payback_summary, compute_cohort_retention_ltv\n"
                "from src.config import CHARTS_DIR\n"
                "from src.loader import load_all_tables\n"
                "from src.viz_theme import CHANNEL_COLORS, apply_marketpulse_theme\n\n"
                "apply_marketpulse_theme()\n"
                "tables = load_all_tables()\n"
                "cohort_df = compute_cohort_retention_ltv(tables['customers'], tables['orders'])\n"
                "payback = compute_channel_payback_summary(cohort_df)\n"
                "payback"
            ),
            new_code_cell(
                "fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))\n"
                "for ch, grp in cohort_df.groupby('acquisition_channel'):\n"
                "    g = grp.sort_values('month_number')\n"
                "    c = CHANNEL_COLORS[ch]\n"
                "    ax1.plot(g['month_number'], g['retention_pct'], marker='o', linewidth=2.2, color=c, label=ch)\n"
                "    ax2.plot(g['month_number'], g['ltv_to_cac_ratio'], marker='s', linewidth=2.2, color=c, label=ch)\n\n"
                "ax1.set_title('Monthly Retention Curve by Channel')\n"
                "ax1.set_xlabel('Months Since Signup')\n"
                "ax1.set_ylabel('Retention (%)')\n"
                "ax1.legend()\n\n"
                "ax2.axhline(1.0, color='#0F172A', linestyle='--', label='1.0x CAC Payback')\n"
                "ax2.set_title('Cumulative CM2 LTV / CAC Ratio')\n"
                "ax2.set_xlabel('Months Since Signup')\n"
                "ax2.set_ylabel('LTV : CAC Multiple')\n"
                "ax2.legend()\n"
                "plt.tight_layout()\n"
                "fig.savefig(CHARTS_DIR / '04_cohort_ltv_payback.png', dpi=150)\n"
                "plt.show()"
            ),
        ],
    )

    # 05: SKU Spoilage & Stockouts
    _save_nb(
        "05_sku_spoilage_and_stockouts.ipynb",
        [
            new_markdown_cell(
                "# 05 — Category Spoilage, Stockouts & ABC–XYZ Inventory Matrix\n\n"
                "Evaluates the classic quick-commerce trade-off: Fresh Produce & Dairy drive basket frequency but incur elevated spoilage and stockouts compared to Staples & Personal Care."
            ),
            new_code_cell(
                "import matplotlib.pyplot as plt\n"
                "from src.config import CHARTS_DIR\n"
                "from src.loader import load_all_tables, run_sql_file\n"
                "from src.sku_spoilage import compute_abc_xyz_matrix\n"
                "from src.viz_theme import PALETTE, apply_marketpulse_theme\n\n"
                "apply_marketpulse_theme()\n"
                "cat_df = run_sql_file('04_sku_spoilage_abc_xyz.sql')\n"
                "cat_df"
            ),
            new_code_cell(
                "tables = load_all_tables()\n"
                "abc_df = compute_abc_xyz_matrix(tables['order_items'], tables['skus'], tables['orders'])\n"
                "abc_df.groupby('abc_xyz', as_index=False).agg(skus=('sku_id', 'count'), net_sales=('net_sales_inr', 'sum'), spoilage=('spoilage_inr', 'sum')).sort_values('net_sales', ascending=False)"
            ),
            new_code_cell(
                "fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))\n"
                "cat_sorted = cat_df.sort_values('net_cm1_margin_pct', ascending=True)\n"
                "ax1.barh(cat_sorted['category'], cat_sorted['net_cm1_margin_pct'], color=PALETTE['teal'])\n"
                "ax1.set_title('Net CM1 Margin % After Spoilage by Category')\n"
                "ax1.set_xlabel('Net CM1 Margin (%)')\n\n"
                "spoil_sorted = cat_df.sort_values('recorded_spoilage_loss_inr', ascending=True)\n"
                "ax2.barh(spoil_sorted['category'], spoil_sorted['recorded_spoilage_loss_inr'] / 1000.0, color=PALETTE['rose'])\n"
                "ax2.set_title('Annual Recorded Spoilage Write-Off (₹ Thousands)')\n"
                "ax2.set_xlabel('Spoilage Loss (₹k)')\n"
                "plt.tight_layout()\n"
                "fig.savefig(CHARTS_DIR / '05_sku_spoilage_matrix.png', dpi=150)\n"
                "plt.show()"
            ),
        ],
    )

    # 06: Pricing A/B Experiments
    _save_nb(
        "06_pricing_ab_experiments.ipynb",
        [
            new_markdown_cell(
                "# 06 — Controlled Pricing A/B Experiment: ₹199 vs ₹299 Free-Delivery Threshold\n\n"
                "Evaluates 8,000 randomized checkout sessions using Sample Ratio Mismatch (SRM) verification, two-proportion z-test on conversion, and Welch's t-test with 95% confidence intervals on CM2 per session."
            ),
            new_code_cell(
                "import matplotlib.pyplot as plt\n"
                "from src.config import CHARTS_DIR\n"
                "from src.experiments import evaluate_ab_experiment\n"
                "from src.loader import load_table, run_sql_file\n"
                "from src.viz_theme import PALETTE, apply_marketpulse_theme\n\n"
                "apply_marketpulse_theme()\n"
                "ab_summary = run_sql_file('05_ab_experiment_metrics.sql')\n"
                "ab_summary"
            ),
            new_code_cell(
                "ab_df = load_table('ab_experiments')\n"
                "res = evaluate_ab_experiment(ab_df)\n"
                "res"
            ),
            new_code_cell(
                "fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))\n"
                "variants = ['Control (₹199)', 'Treatment (₹299)']\n"
                "ax1.bar(variants, [res.conv_control_pct, res.conv_treatment_pct], color=[PALETTE['sky'], PALETTE['amber']], width=0.5)\n"
                "ax1.set_ylim(0, 85)\n"
                "ax1.set_title(f'Checkout Conversion Rate (p={res.conv_p_value:.4f})')\n"
                "ax1.set_ylabel('Conversion (%)')\n\n"
                "ax2.bar(variants, [res.cm2_session_control, res.cm2_session_treatment], color=[PALETTE['slate'], PALETTE['emerald']], width=0.5)\n"
                "ax2.set_title(f'Net CM2 per Session (Lift: +₹{res.cm2_session_lift_inr:.2f}, p={res.cm2_session_p_value:.4f})')\n"
                "ax2.set_ylabel('CM2 per Session (₹)')\n"
                "plt.tight_layout()\n"
                "fig.savefig(CHARTS_DIR / '06_ab_pricing_experiment.png', dpi=150)\n"
                "plt.show()"
            ),
        ],
    )


if __name__ == "__main__":
    build_notebooks()
    print("Generated all 6 notebooks in notebooks/")
