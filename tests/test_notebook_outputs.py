"""Verify all research notebooks exist, contain valid executed outputs, and saved charts."""

from __future__ import annotations

import nbformat

from src.config import CHARTS_DIR, NOTEBOOKS_DIR

EXPECTED_NOTEBOOKS = [
    "01_network_and_store_economics.ipynb",
    "02_order_margin_waterfall.ipynb",
    "03_sla_and_rider_bottlenecks.ipynb",
    "04_cohort_ltv_and_payback.ipynb",
    "05_sku_spoilage_and_stockouts.ipynb",
    "06_pricing_ab_experiments.ipynb",
]

EXPECTED_CHARTS = [
    "01_network_store_economics.png",
    "02_order_margin_waterfall.png",
    "03_sla_bottlenecks.png",
    "04_cohort_ltv_payback.png",
    "05_sku_spoilage_matrix.png",
    "06_ab_pricing_experiment.png",
]


def test_notebooks_are_present_and_valid() -> None:
    for name in EXPECTED_NOTEBOOKS:
        path = NOTEBOOKS_DIR / name
        assert path.exists(), f"Missing notebook: {path}"
        nb = nbformat.read(path, as_version=4)
        assert len(nb.cells) >= 3
        code_cells = [c for c in nb.cells if c.cell_type == "code"]
        assert all(c.get("execution_count") is not None for c in code_cells), (
            f"Unexecuted code cells found in {name}"
        )


def test_charts_generated_when_notebooks_executed() -> None:
    for chart in EXPECTED_CHARTS:
        assert (CHARTS_DIR / chart).exists(), f"Missing generated chart: {chart}"
