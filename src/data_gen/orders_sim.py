"""Generate orders, order_items, and store_inventory_daily with calibrated unit economics."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import (
    CITY_METADATA,
    DELIVERY_FEE_BY_TIER,
    END_DATE,
    FREE_DELIVERY_THRESHOLD_INR,
    HANDLING_FEE_BY_TIER,
    PAYMENT_GATEWAY_RATE,
    RAIN_SURGE_FEE_INR,
    SLA_TARGET_MIN,
    START_DATE,
)

# Monthly retention probabilities by acquisition channel (Month 1..11 decay curves)
CHANNEL_RETENTION_DECAY = {
    "Organic": 0.87,
    "Referral": 0.83,
    "Performance Ads": 0.72,
    "Deep-Discount Coupon": 0.52,
}

CATEGORY_WEIGHTS_BY_PEAK = {
    "morning": np.array([0.24, 0.36, 0.10, 0.18, 0.06, 0.06]),
    "midday": np.array([0.22, 0.20, 0.16, 0.22, 0.12, 0.08]),
    "evening": np.array([0.16, 0.18, 0.30, 0.12, 0.08, 0.16]),
    "late": np.array([0.06, 0.10, 0.42, 0.06, 0.08, 0.28]),
}


def _sample_hour(rng: np.random.Generator, size: int) -> np.ndarray:
    hours = np.arange(6, 24)
    probs = np.array(
        [
            0.02, 0.05, 0.08, 0.08, 0.06, 0.05,
            0.05, 0.04, 0.04, 0.04, 0.05, 0.07,
            0.10, 0.11, 0.08, 0.04, 0.025, 0.015,
        ]
    )
    probs = probs / probs.sum()
    return rng.choice(hours, size=size, p=probs)


def generate_orders_and_items(
    rng: np.random.Generator,
    n_orders: int,
    stores_df: pd.DataFrame,
    skus_df: pd.DataFrame,
    customers_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Generate orders, order_items, and daily store inventory snapshots."""
    end_dt = pd.Timestamp(END_DATE)
    start_dt = pd.Timestamp(START_DATE)
    months_list = pd.date_range(start_dt, end_dt, freq="MS").strftime("%Y-%m").tolist()
    month_to_idx = {m: i for i, m in enumerate(months_list)}

    # Pre-index stores by city
    stores_by_city: dict[str, list[str]] = {
        city: grp["store_id"].tolist() for city, grp in stores_df.groupby("city")
    }
    store_meta = stores_df.set_index("store_id").to_dict(orient="index")

    # Assign each customer an engagement score and generate order-month pairs matching cohort decay
    cust_ids = customers_df["customer_id"].values
    cust_cities = customers_df["city"].values
    cust_channels = customers_df["acquisition_channel"].values
    cust_cohorts = customers_df["cohort_month"].values

    candidate_cust_idx = []
    candidate_months = []

    for idx in range(len(customers_df)):
        ch = str(cust_channels[idx])
        c_month_idx = month_to_idx[str(cust_cohorts[idx])]
        decay = CHANNEL_RETENTION_DECAY[ch]
        base_orders_per_active_month = {
            "Organic": 2.3,
            "Referral": 2.0,
            "Performance Ads": 1.6,
            "Deep-Discount Coupon": 1.4,
        }[ch]

        # Month 0 always active (signup order)
        n_m0 = max(1, int(rng.poisson(base_orders_per_active_month * 0.9)))
        for _ in range(n_m0):
            candidate_cust_idx.append(idx)
            candidate_months.append(months_list[c_month_idx])

        active = True
        for m_offset in range(1, len(months_list) - c_month_idx):
            # Retention probability decays with tenure; steep early drop for coupon buyers
            p_ret = decay ** (0.85 if m_offset > 2 else 1.15)
            if active and rng.random() < p_ret:
                n_ord = max(1, int(rng.poisson(base_orders_per_active_month)))
                for _ in range(n_ord):
                    candidate_cust_idx.append(idx)
                    candidate_months.append(months_list[c_month_idx + m_offset])
            else:
                # Small chance of reactivation for Organic/Referral
                if ch in ("Organic", "Referral") and rng.random() < 0.08:
                    active = True
                    candidate_cust_idx.append(idx)
                    candidate_months.append(months_list[c_month_idx + m_offset])
                else:
                    active = False

    # Sample or expand smoothly to exact n_orders while preserving cohort & channel distributions
    cand_idx_arr = np.array(candidate_cust_idx)
    cand_mon_arr = np.array(candidate_months)
    if len(cand_idx_arr) >= n_orders:
        sel = rng.choice(len(cand_idx_arr), size=n_orders, replace=False)
    else:
        extra = rng.choice(len(cand_idx_arr), size=n_orders - len(cand_idx_arr), replace=True)
        sel = np.concatenate([np.arange(len(cand_idx_arr)), extra])

    chosen_cust_idx = cand_idx_arr[sel]
    chosen_months = cand_mon_arr[sel]

    # Sample timestamps within each chosen month
    hours = _sample_hour(rng, n_orders)
    minutes = rng.integers(0, 60, size=n_orders)
    seconds = rng.integers(0, 60, size=n_orders)

    order_timestamps = []
    for m_str, hr, mn, sc in zip(chosen_months, hours, minutes, seconds):
        m_start = pd.Timestamp(f"{m_str}-01")
        days_in_m = m_start.days_in_month
        day = int(rng.integers(1, days_in_m + 1))
        order_timestamps.append(pd.Timestamp(year=m_start.year, month=m_start.month, day=day, hour=int(hr), minute=int(mn), second=int(sc)))

    order_ts_series = pd.to_datetime(order_timestamps)
    sort_idx = np.argsort(order_ts_series.values)
    chosen_cust_idx = chosen_cust_idx[sort_idx]
    chosen_months = chosen_months[sort_idx]
    order_ts_series = order_ts_series[sort_idx]
    hours = hours[sort_idx]

    # Pre-group SKUs by category for fast sampling
    categories = list(skus_df["category"].unique())
    cat_sku_indices = {
        cat: skus_df.index[skus_df["category"] == cat].to_numpy() for cat in categories
    }
    sku_ids = skus_df["sku_id"].to_numpy()
    sku_mrp = skus_df["mrp"].to_numpy()
    sku_cogs = skus_df["unit_cogs"].to_numpy()
    sku_spoilage = skus_df["spoilage_rate"].to_numpy()

    orders_rows = []
    items_rows = []

    for ord_i in range(n_orders):
        order_id = f"ORD-{ord_i + 1:06d}"
        c_idx = int(chosen_cust_idx[ord_i])
        customer_id = str(cust_ids[c_idx])
        city = str(cust_cities[c_idx])
        channel = str(cust_channels[c_idx])

        city_stores = stores_by_city[city]
        # Older stores receive slightly higher share of orders
        store_weights = np.array([0.8 + 0.05 * store_meta[s]["store_age_months"] for s in city_stores])
        store_weights /= store_weights.sum()
        store_id = str(rng.choice(city_stores, p=store_weights))
        s_info = store_meta[store_id]
        city_tier = str(s_info["city_tier"])

        ts = order_ts_series[ord_i]
        hr = int(hours[ord_i])
        is_peak = bool((8 <= hr <= 10) or (18 <= hr <= 22))

        # Weather condition calibrated by city + monsoon months (Jun-Sep)
        base_rain_p = CITY_METADATA[city]["rain_prob"]
        monsoon_mult = 1.85 if ts.month in (6, 7, 8, 9) else 0.75
        p_rain_total = min(0.45, base_rain_p * monsoon_mult)
        w_roll = rng.random()
        if w_roll < p_rain_total * 0.28:
            weather = "Heavy Rain"
        elif w_roll < p_rain_total:
            weather = "Rain"
        elif w_roll < p_rain_total + 0.22:
            weather = "Cloudy"
        else:
            weather = "Clear"

        if hr < 11:
            daypart = "morning"
        elif hr < 17:
            daypart = "midday"
        elif hr < 22:
            daypart = "evening"
        else:
            daypart = "late"

        # Basket size & discount depth vary by acquisition channel
        n_lines = int(rng.choice([2, 3, 4, 5, 6, 7], p=[0.16, 0.25, 0.26, 0.17, 0.10, 0.06]))
        if channel == "Deep-Discount Coupon":
            n_lines = max(2, n_lines - 1)
            disc_rate = float(rng.uniform(0.10, 0.18))
        elif channel == "Performance Ads":
            disc_rate = float(rng.uniform(0.05, 0.11))
        elif channel == "Referral":
            disc_rate = float(rng.uniform(0.04, 0.09))
        else:
            disc_rate = float(rng.uniform(0.02, 0.07))

        cat_probs = CATEGORY_WEIGHTS_BY_PEAK[daypart]
        chosen_cats = rng.choice(categories, size=n_lines, p=cat_probs)

        picked_skus = []
        seen = set()
        for cat in chosen_cats:
            pool = cat_sku_indices[cat]
            s_idx = int(rng.choice(pool))
            if s_idx not in seen:
                seen.add(s_idx)
                picked_skus.append(s_idx)

        gmv_mrp = 0.0
        item_discount = 0.0
        cogs = 0.0
        spoilage_alloc = 0.0
        total_units = 0

        for s_idx in picked_skus:
            qty = int(rng.choice([1, 2, 3], p=[0.74, 0.21, 0.05]))
            mrp_val = float(sku_mrp[s_idx])
            cogs_val = float(sku_cogs[s_idx])
            spoil_r = float(sku_spoilage[s_idx])

            line_mrp = round(qty * mrp_val, 2)
            line_disc = round(line_mrp * disc_rate * rng.uniform(0.85, 1.15), 2)
            line_disc = min(line_disc, round(line_mrp * 0.25, 2))
            line_net = round(line_mrp - line_disc, 2)
            line_cogs = round(qty * cogs_val, 2)
            line_spoil = round(line_cogs * spoil_r, 2)

            items_rows.append(
                {
                    "order_id": order_id,
                    "sku_id": str(sku_ids[s_idx]),
                    "quantity": qty,
                    "line_mrp": line_mrp,
                    "line_discount": line_disc,
                    "line_net_revenue": line_net,
                    "line_cogs": line_cogs,
                    "line_spoilage_alloc": line_spoil,
                }
            )

            gmv_mrp += line_mrp
            item_discount += line_disc
            cogs += line_cogs
            spoilage_alloc += line_spoil
            total_units += qty

        gmv_mrp = round(gmv_mrp, 2)
        item_discount = round(item_discount, 2)
        net_item_revenue = round(gmv_mrp - item_discount, 2)
        cogs = round(cogs, 2)
        spoilage_alloc = round(spoilage_alloc, 2)

        delivery_fee = 0.0 if net_item_revenue >= FREE_DELIVERY_THRESHOLD_INR else DELIVERY_FEE_BY_TIER[city_tier]
        rain_surge_fee = RAIN_SURGE_FEE_INR if weather in ("Rain", "Heavy Rain") else 0.0
        handling_fee = HANDLING_FEE_BY_TIER[city_tier]
        net_revenue = round(net_item_revenue + delivery_fee + rain_surge_fee + handling_fee, 2)

        cm1 = round(net_revenue - cogs - spoilage_alloc, 2)

        distance_km = round(float(rng.uniform(0.45, 3.4)), 2)
        base_rider = 34.0 if city_tier == "Tier-2" else 40.0
        rain_rider_bonus = 10.0 if weather == "Rain" else (16.0 if weather == "Heavy Rain" else 0.0)
        peak_rider_bonus = 5.0 if is_peak else 0.0
        rider_payout = round(base_rider + 4.8 * distance_km + rain_rider_bonus + peak_rider_bonus, 2)

        packaging_cost = round(5.5 + 0.65 * len(picked_skus), 2)
        payment_gateway_fee = round(net_revenue * PAYMENT_GATEWAY_RATE, 2)
        cm2 = round(cm1 - rider_payout - packaging_cost - payment_gateway_fee, 2)

        # Delivery stage latencies (min)
        pick_base = 2.1 + 0.25 * total_units + (1.45 if is_peak else 0.0)
        pick_pack_min = round(float(max(1.2, rng.normal(pick_base, 0.55))), 2)

        wait_base = 1.4 + (1.3 if is_peak else 0.0) + (1.7 if weather == "Rain" else (3.1 if weather == "Heavy Rain" else 0.0))
        rider_wait_min = round(float(max(0.6, rng.normal(wait_base, 0.65))), 2)

        speed_factor = 2.1 if weather == "Clear" else (2.3 if weather == "Cloudy" else (3.1 if weather == "Rain" else 4.0))
        transit_base = 1.2 + distance_km * speed_factor + (0.9 if is_peak else 0.0)
        transit_min = round(float(max(1.0, rng.normal(transit_base, 0.75))), 2)

        total_delivery_min = round(pick_pack_min + rider_wait_min + transit_min, 2)
        sla_breached = bool(total_delivery_min > SLA_TARGET_MIN)

        orders_rows.append(
            {
                "order_id": order_id,
                "customer_id": customer_id,
                "store_id": store_id,
                "order_ts": ts,
                "order_month": str(chosen_months[ord_i]),
                "weather_condition": weather,
                "is_peak_hour": is_peak,
                "distance_km": distance_km,
                "gmv_mrp": gmv_mrp,
                "item_discount": item_discount,
                "net_item_revenue": net_item_revenue,
                "delivery_fee": delivery_fee,
                "rain_surge_fee": rain_surge_fee,
                "handling_fee": handling_fee,
                "net_revenue": net_revenue,
                "cogs": cogs,
                "spoilage_alloc": spoilage_alloc,
                "cm1": cm1,
                "rider_payout": rider_payout,
                "packaging_cost": packaging_cost,
                "payment_gateway_fee": payment_gateway_fee,
                "cm2": cm2,
                "store_overhead_alloc": 0.0,  # populated below from monthly store volume
                "cm3": 0.0,
                "pick_pack_min": pick_pack_min,
                "rider_wait_min": rider_wait_min,
                "transit_min": transit_min,
                "total_delivery_min": total_delivery_min,
                "sla_breached": sla_breached,
            }
        )

    orders_df = pd.DataFrame(orders_rows)
    items_df = pd.DataFrame(items_rows)

    # Allocate store monthly fixed overhead across store-month orders (operating leverage)
    store_month_counts = (
        orders_df.groupby(["store_id", "order_month"])["order_id"]
        .transform("count")
        .to_numpy()
    )
    fixed_cost_map = stores_df.set_index("store_id")["monthly_fixed_cost"].to_dict()
    store_fixed_arr = orders_df["store_id"].map(fixed_cost_map).to_numpy()
    # Scale fixed cost proportionally to simulated network sample density so mature
    # high-volume dark stores achieve positive CM3 while nascent stores remain negative
    scale_factor = 0.019
    overhead_alloc = np.round((store_fixed_arr * scale_factor) / store_month_counts, 2)
    orders_df["store_overhead_alloc"] = overhead_alloc
    orders_df["cm3"] = np.round(orders_df["cm2"].to_numpy() - overhead_alloc, 2)

    # Build store_inventory_daily consistent with actual order_items sold per store/date/category
    sku_cat_map = skus_df.set_index("sku_id")["category"].to_dict()
    sku_spoil_map = skus_df.set_index("sku_id")["spoilage_rate"].to_dict()
    sku_cogs_map = skus_df.set_index("sku_id")["unit_cogs"].to_dict()

    items_enriched = items_df.merge(
        orders_df[["order_id", "store_id", "order_ts"]],
        on="order_id",
        how="left",
    )
    items_enriched["date"] = items_enriched["order_ts"].dt.date
    items_enriched["category"] = items_enriched["sku_id"].map(sku_cat_map)
    items_enriched["avg_unit_cogs"] = items_enriched["sku_id"].map(sku_cogs_map)
    items_enriched["spoil_rate"] = items_enriched["sku_id"].map(sku_spoil_map)

    inv_agg = (
        items_enriched.groupby(["date", "store_id", "category"], as_index=False)
        .agg(
            sold_units=("quantity", "sum"),
            avg_cogs=("avg_unit_cogs", "mean"),
            avg_spoil_rate=("spoil_rate", "mean"),
        )
    )
    n_inv = len(inv_agg)
    expected_spoil = np.maximum(0.0, inv_agg["sold_units"].to_numpy() * inv_agg["avg_spoil_rate"].to_numpy() * 1.1)
    spoiled_units = rng.poisson(expected_spoil).astype(int)
    buffer_units = rng.integers(8, 35, size=n_inv)
    opening_units = inv_agg["sold_units"].to_numpy() + spoiled_units + buffer_units
    stockout_events = rng.poisson(
        np.where(inv_agg["category"].isin(["Fresh Produce", "Dairy & Bread"]), 1.1, 0.35)
    )
    spoilage_loss_inr = np.round(spoiled_units * inv_agg["avg_cogs"].to_numpy(), 2)

    inventory_df = pd.DataFrame(
        {
            "date": inv_agg["date"],
            "store_id": inv_agg["store_id"],
            "category": inv_agg["category"],
            "opening_units": opening_units,
            "sold_units": inv_agg["sold_units"].astype(int),
            "spoiled_units": spoiled_units,
            "stockout_events": stockout_events.astype(int),
            "spoilage_loss_inr": spoilage_loss_inr,
        }
    )

    return orders_df, items_df, inventory_df
