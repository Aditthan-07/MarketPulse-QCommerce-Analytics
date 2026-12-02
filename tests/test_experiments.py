"""Tests for statistical A/B experimentation engine."""

from __future__ import annotations

import pandas as pd

from src.experiments import evaluate_ab_experiment, summarize_ab_experiment


def test_ab_experiment_statistical_evaluation(mini_warehouse: dict[str, object]) -> None:
    ab_df = mini_warehouse["tables"]["ab_experiments"]
    summary = summarize_ab_experiment(ab_df)
    assert list(summary["variant"]) == ["control_199", "treatment_299"]

    result = evaluate_ab_experiment(ab_df)
    assert result.srm_passed, f"Unexpected SRM failure: p={result.srm_p_value}"
    assert result.aov_treatment > result.aov_control
    assert result.cm2_session_ci_low < result.cm2_session_lift_inr < result.cm2_session_ci_high


def test_srm_detector_flags_imbalanced_split() -> None:
    skewed = pd.DataFrame(
        {
            "session_id": [f"S-{i}" for i in range(1000)],
            "customer_id": ["C-1"] * 1000,
            "city_tier": ["Tier-1"] * 1000,
            "variant": ["control_199"] * 650 + ["treatment_299"] * 350,
            "converted": [True] * 1000,
            "net_item_revenue": [450.0] * 1000,
            "delivery_fee": [0.0] * 1000,
            "cm2_inr": [40.0] * 1000,
        }
    )
    res = evaluate_ab_experiment(skewed)
    assert not res.srm_passed
