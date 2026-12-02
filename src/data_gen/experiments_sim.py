"""Generate A/B pricing experiment dataset (Free-Delivery Threshold ₹199 vs ₹299)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import DELIVERY_FEE_BY_TIER, HANDLING_FEE_BY_TIER, PAYMENT_GATEWAY_RATE


def generate_ab_experiments(
    rng: np.random.Generator,
    customers_df: pd.DataFrame,
    n_sessions: int = 8000,
) -> pd.DataFrame:
    """Simulate a 30-day 50/50 randomized checkout test comparing ₹199 vs ₹299 free delivery."""
    sampled_cust = customers_df.sample(n=n_sessions, replace=True, random_state=int(rng.integers(0, 100_000)))
    variants = rng.choice(["control_199", "treatment_299"], size=n_sessions, p=[0.5, 0.5])

    rows = []
    for idx, ((_, c_row), variant) in enumerate(zip(sampled_cust.iterrows(), variants)):
        tier = str(c_row["city_tier"])
        # Treatment slightly lowers checkout conversion (-2.5 pts) but lifts basket size & fee capture
        p_conv = 0.695 if variant == "control_199" else 0.670
        if tier == "Tier-2":
            p_conv -= 0.015

        converted = bool(rng.random() < p_conv)
        if not converted:
            net_item_rev = 0.0
            delivery_fee = 0.0
            cm2_inr = 0.0
        else:
            if variant == "control_199":
                base_basket = rng.normal(465.0, 135.0)
                net_item_rev = round(float(np.clip(base_basket, 120.0, 1450.0)), 2)
                threshold = 199.0
            else:
                # Some shoppers add 1-2 extra items to cross the ₹299 threshold
                base_basket = rng.normal(530.0, 145.0)
                net_item_rev = round(float(np.clip(base_basket, 135.0, 1550.0)), 2)
                threshold = 299.0

            delivery_fee = 0.0 if net_item_rev >= threshold else DELIVERY_FEE_BY_TIER[tier]
            handling = HANDLING_FEE_BY_TIER[tier]
            net_rev = net_item_rev + delivery_fee + handling
            gross_margin_rate = float(rng.uniform(0.21, 0.25))
            cogs_spoil = net_item_rev * (1.0 - gross_margin_rate)
            rider_pkg = 46.0 if tier == "Tier-2" else 53.0
            pg_fee = net_rev * PAYMENT_GATEWAY_RATE
            cm2_inr = round(net_rev - cogs_spoil - rider_pkg - pg_fee, 2)

        rows.append(
            {
                "session_id": f"SESS-{idx + 1:05d}",
                "customer_id": str(c_row["customer_id"]),
                "city_tier": tier,
                "variant": str(variant),
                "converted": converted,
                "net_item_revenue": net_item_rev,
                "delivery_fee": float(delivery_fee),
                "cm2_inr": cm2_inr,
            }
        )
    return pd.DataFrame(rows)
