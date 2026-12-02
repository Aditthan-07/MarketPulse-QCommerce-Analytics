"""Statistical A/B experimentation engine: SRM check, z-test, Welch's t-test, and CI."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats


@dataclass(frozen=True)
class ExperimentResult:
    """Statistical evaluation summary for control_199 vs treatment_299."""

    n_control: int
    n_treatment: int
    srm_p_value: float
    srm_passed: bool
    conv_control_pct: float
    conv_treatment_pct: float
    conv_lift_pct_pts: float
    conv_p_value: float
    aov_control: float
    aov_treatment: float
    aov_lift_inr: float
    aov_p_value: float
    cm2_session_control: float
    cm2_session_treatment: float
    cm2_session_lift_inr: float
    cm2_session_ci_low: float
    cm2_session_ci_high: float
    cm2_session_p_value: float


def summarize_ab_experiment(ab_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate experiment metrics matching sql/05_ab_experiment_metrics.sql."""
    rows = []
    for variant, grp in ab_df.groupby("variant"):
        conv = grp[grp["converted"]]
        rows.append(
            {
                "variant": variant,
                "sessions": int(len(grp)),
                "conversions": int(grp["converted"].sum()),
                "conversion_rate_pct": round(100.0 * float(grp["converted"].mean()), 2),
                "avg_converted_aov": round(float(conv["net_item_revenue"].mean()), 2),
                "avg_delivery_fee_paid": round(float(conv["delivery_fee"].mean()), 2),
                "cm2_per_session_inr": round(float(grp["cm2_inr"].mean()), 2),
                "cm2_per_order_inr": round(float(conv["cm2_inr"].mean()), 2),
                "total_cm2_inr": round(float(grp["cm2_inr"].sum()), 2),
            }
        )
    return pd.DataFrame(rows).sort_values("variant").reset_index(drop=True)


def evaluate_ab_experiment(
    ab_df: pd.DataFrame,
    control_name: str = "control_199",
    treatment_name: str = "treatment_299",
    srm_alpha: float = 0.001,
) -> ExperimentResult:
    """Run Sample Ratio Mismatch (SRM), conversion z-test, and Welch t-tests with 95% CIs."""
    ctrl = ab_df[ab_df["variant"] == control_name]
    trt = ab_df[ab_df["variant"] == treatment_name]
    n_c, n_t = len(ctrl), len(trt)
    if n_c == 0 or n_t == 0:
        raise ValueError("Both control and treatment variants must have non-zero sessions.")

    # 1. Sample Ratio Mismatch (Chi-square goodness of fit on 50/50 split)
    expected = (n_c + n_t) / 2.0
    _, srm_p = stats.chisquare([n_c, n_t], f_exp=[expected, expected])

    # 2. Two-proportion z-test for checkout conversion rate
    p_c = float(ctrl["converted"].mean())
    p_t = float(trt["converted"].mean())
    p_pool = (ctrl["converted"].sum() + trt["converted"].sum()) / (n_c + n_t)
    se_pool = np.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_c + 1.0 / n_t))
    z_stat = (p_t - p_c) / se_pool if se_pool > 0 else 0.0
    conv_p = float(2.0 * stats.norm.sf(abs(z_stat)))

    # 3. Welch's t-test on converted AOV
    aov_c = ctrl.loc[ctrl["converted"], "net_item_revenue"].to_numpy()
    aov_t = trt.loc[trt["converted"], "net_item_revenue"].to_numpy()
    _, aov_p = stats.ttest_ind(aov_t, aov_c, equal_var=False)

    # 4. Welch's t-test & 95% CI on net CM2 per session (primary North Star metric)
    cm2_c = ctrl["cm2_inr"].to_numpy()
    cm2_t = trt["cm2_inr"].to_numpy()
    _, cm2_p = stats.ttest_ind(cm2_t, cm2_c, equal_var=False)

    mean_c, mean_t = float(cm2_c.mean()), float(cm2_t.mean())
    diff = mean_t - mean_c
    se_diff = float(np.sqrt(cm2_c.var(ddof=1) / n_c + cm2_t.var(ddof=1) / n_t))
    ci_low = diff - 1.96 * se_diff
    ci_high = diff + 1.96 * se_diff

    return ExperimentResult(
        n_control=n_c,
        n_treatment=n_t,
        srm_p_value=round(float(srm_p), 4),
        srm_passed=bool(srm_p >= srm_alpha),
        conv_control_pct=round(100.0 * p_c, 2),
        conv_treatment_pct=round(100.0 * p_t, 2),
        conv_lift_pct_pts=round(100.0 * (p_t - p_c), 2),
        conv_p_value=round(conv_p, 6),
        aov_control=round(float(aov_c.mean()), 2),
        aov_treatment=round(float(aov_t.mean()), 2),
        aov_lift_inr=round(float(aov_t.mean() - aov_c.mean()), 2),
        aov_p_value=round(float(aov_p), 6),
        cm2_session_control=round(mean_c, 2),
        cm2_session_treatment=round(mean_t, 2),
        cm2_session_lift_inr=round(diff, 2),
        cm2_session_ci_low=round(ci_low, 2),
        cm2_session_ci_high=round(ci_high, 2),
        cm2_session_p_value=round(float(cm2_p), 6),
    )
