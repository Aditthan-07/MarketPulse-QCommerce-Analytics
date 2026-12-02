# Economic Model & Unit-Economics Specification

**MarketPulse** models a 12-month Indian quick-commerce network (`2025-12-01` to `2026-11-30`) operating **18 dark stores** across **5 Indian cities** (Tier-1: Bengaluru, Mumbai, Delhi-NCR; Tier-2: Chennai, Coimbatore).

---

## 1. Contribution Margin Hierarchy (INR)

Every order obeys strict additive accounting invariants verified by `src/validators.py`:

| Stage | Metric | Exact Formula | Business Meaning |
| :--- | :--- | :--- | :--- |
| **Top Line** | `net_item_revenue` | `gmv_mrp - item_discount` | Actual merchandise value paid by customer |
| **Customer Fees** | `net_revenue` | `net_item_revenue + delivery_fee + rain_surge_fee + handling_fee` | Total order realization (excl. GST pass-through) |
| **CM1 (Gross Margin)** | `cm1` | `net_revenue - cogs - spoilage_alloc` | Margin after wholesale product cost & perishable shrinkage |
| **CM2 (Order Contribution)** | `cm2` | `cm1 - rider_payout - packaging_cost - payment_gateway_fee` | Variable profit after last-mile delivery & payment rails |
| **CM3 (Store Net Margin)** | `cm3` | `cm2 - store_overhead_alloc` | Fully loaded order contribution after dark-store rent & staff |

### Cost & Fee Rules
- **Free Delivery Threshold:** Default `₹199`. Orders below threshold pay a base delivery fee (`₹25` in Tier-2, `₹29` in Tier-1).
- **Rain Surge Fee:** `₹20` applied automatically during `Rain` / `Heavy Rain` slots.
- **Handling Fee:** `₹5` (Tier-2) or `₹7` (Tier-1).
- **Payment Gateway Fee:** `round(0.016 * net_revenue, 2)` reflecting ~82% UPI + ~18% cards/wallets.
- **Store Overhead Allocation:** `store_monthly_fixed_cost / store_monthly_orders`, creating realistic **operating leverage** as mature dark stores scale past `2,000+` orders/month.

---

## 2. SLA Decomposition & Bottleneck Invariant

Every delivered order satisfies:

```text
total_delivery_min = pick_pack_min + rider_wait_min + transit_min
```

- **Target SLA:** `12.0` minutes (`sla_breached = total_delivery_min > 12.0`).
- **Peak & Weather Multipliers:** Evening peaks (`18:00–22:00`) strain `pick_pack_min` and `rider_wait_min`; rain primarily slows `transit_min` and tightens rider supply (`rider_wait_min`).

---

## 3. Cohort Economics & Experimentation

- **Customer Acquisition Channels:** `Organic`, `Referral`, `Performance Ads`, `Deep-Discount Coupon`.
  - `Deep-Discount Coupon` users show higher Month-0 volume but steeper churn (`Month-3` & `Month-6` decay), allowing realistic **LTV vs. CAC payback** comparison.
- **Controlled A/B Pricing Experiment:** 30-day randomized user-level split (`50/50`) comparing:
  - **Control (`A`):** Free delivery at `₹199`
  - **Treatment (`B`):** Free delivery raised to `₹299`
  - Evaluates Sample Ratio Mismatch (SRM), conversion rate, AOV lift, and net **CM2 per session**.
