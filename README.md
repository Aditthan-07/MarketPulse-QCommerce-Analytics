# MarketPulse — Quick-Commerce Unit Economics & Dark-Store Analytics

<div align="center">

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![DuckDB](https://img.shields.io/badge/DuckDB-Analytical_SQL-FFF000?style=for-the-badge&logo=duckdb&logoColor=black)](https://duckdb.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Interactive_Simulator-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![CI](https://github.com/Aditthan-07/MarketPulse-QCommerce-Analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/Aditthan-07/MarketPulse-QCommerce-Analytics/actions)
[![Tests](https://img.shields.io/badge/Pytest-11_Passed-10B981?style=for-the-badge)](tests/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](LICENSE)

**An end-to-end quantitative data analytics suite and interactive simulation platform evaluating unit economics, dark-store P&L waterfalls, last-mile SLA bottlenecks, cohort LTV/CAC payback, SKU spoilage, and pricing A/B experimentation across Indian quick-commerce networks.**

</div>

![MarketPulse Executive Dashboard](assets/charts/marketpulse_executive_dashboard.png)

---

## Executive Snapshot (`42,000` Orders · `18` Dark Stores · `5` Cities)

| Metric | Network Result | Key Insight |
| :--- | :---: | :--- |
| **Average Basket (AOV)** | **₹533.56** | Orders in `₹200–₹349` earn only **₹0.75 CM2** ("free-delivery dead zone") |
| **CM1 / Order** | **₹122.48** (`22.40%`) | Strongest in **Personal Care (`27.21%`)**, compressed in **Dairy (`15.43%`)** |
| **CM2 / Order** | **₹52.72** | Driven down by **₹53.01** avg rider payout + **₹8.01** packaging + PG fees |
| **CM3 / Order** | **+₹3.33** | **11 of 18 stores** are CM3-profitable; Tier-2 stores lead on lower rent |
| **12-Min SLA Breach Rate** | **57%–62%** | **Heavy Rain** pushes peak delivery above **20 min** via transit & rider wait |
| **Organic vs. Coupon LTV:CAC** | **14.58x vs. 0.02x** | Deep-discount coupon cohorts churn **90.7%** by Month 3 and never pay back |
| **A/B Test (`₹199 → ₹299`)** | **+₹9.16 CM2 / session** | `95% CI [₹7.48, ₹10.83]`, `p < 0.0001` despite `-1.90 pt` conversion dip |

---

## Architecture & SQL–Python Parity

```text
  scripts/build_dataset.py ──▶ data/raw/*.csv & data/processed/*.parquet
             │                             │
             ▼                             ▼
   src/validators.py             data/warehouse/marketpulse.duckdb
   (Accounting & SLA             (sql/*.sql analytical queries)
    Invariants)                            │
             │                             ▼
             └────────▶ tests/test_sql_python_parity.py ◀──── src/*.py modules
                                           │
                    ┌──────────────────────┴──────────────────────┐
                    ▼                                             ▼
        notebooks/ (01..06)                              app.py (Streamlit)
     Executed Research & Charts                    Interactive What-If Simulator
```

---

## Research Notebooks

| Notebook | Analytical Focus | Output Chart |
| :--- | :--- | :--- |
| [`01_network_and_store_economics.ipynb`](notebooks/01_network_and_store_economics.ipynb) | City-tier store P&L & operating leverage across 18 dark stores | [`01_network_store_economics.png`](assets/charts/01_network_store_economics.png) |
| [`02_order_margin_waterfall.ipynb`](notebooks/02_order_margin_waterfall.ipynb) | Per-order GMV → CM3 bridge & AOV breakeven curve | [`02_order_margin_waterfall.png`](assets/charts/02_order_margin_waterfall.png) |
| [`03_sla_and_rider_bottlenecks.ipynb`](notebooks/03_sla_and_rider_bottlenecks.ipynb) | Pick/wait/transit decomposition under peak & rain conditions | [`03_sla_bottlenecks.png`](assets/charts/03_sla_bottlenecks.png) |
| [`04_cohort_ltv_and_payback.ipynb`](notebooks/04_cohort_ltv_and_payback.ipynb) | Monthly cohort retention curves & CM2 LTV : CAC payback | [`04_cohort_ltv_payback.png`](assets/charts/04_cohort_ltv_payback.png) |
| [`05_sku_spoilage_and_stockouts.ipynb`](notebooks/05_sku_spoilage_and_stockouts.ipynb) | Category spoilage write-offs & ABC–XYZ inventory matrix | [`05_sku_spoilage_matrix.png`](assets/charts/05_sku_spoilage_matrix.png) |
| [`06_pricing_ab_experiments.ipynb`](notebooks/06_pricing_ab_experiments.ipynb) | Free-delivery threshold (`₹199 vs ₹299`) SRM, z-test & Welch CI | [`06_ab_pricing_experiment.png`](assets/charts/06_ab_pricing_experiment.png) |

---

## Quick Start

```bash
# 1. Clone and enter project
git clone https://github.com/Aditthan-07/MarketPulse-QCommerce-Analytics.git
cd MarketPulse-QCommerce-Analytics

# 2. Create virtual environment & install dependencies
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

# 3. Build dataset, Parquet files, and DuckDB warehouse
python scripts/build_dataset.py

# 4. Run full test suite (invariants, SQL/Python parity, notebooks) and linter
pytest
ruff check src scripts tests app.py

# 5. Launch interactive Streamlit Unit Economics Simulator
streamlit run app.py
```

---

## Documentation
- [**Economic Model & Formulas**](docs/ECONOMIC_MODEL.md) — includes validated simulator bounds for AOV, margin/spoilage percentages, costs, and monthly order volume.
- [**Data Dictionary (7 Tables)**](docs/DATA_DICTIONARY.md)
- [**Key Business Findings**](docs/KEY_FINDINGS.md)
