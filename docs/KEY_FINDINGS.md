# Key Executive Findings — MarketPulse

Quantitative conclusions derived from **42,000 orders**, **161,866 line items**, **18 dark stores**, **6,000 customer cohorts**, and **8,000 A/B checkout sessions** (`2025-12-01` to `2026-11-30`).

---

## 1. The "₹200–₹349 Dead Zone" & Store Operating Leverage
- Across the network, average AOV is **₹533.56**, generating **₹122.48 CM1** (`22.40%`), **₹52.72 CM2**, and **+₹3.33 CM3** per order after **₹49.39** store fixed overhead allocation.
- Orders in the **₹200–₹349** bucket earn just **₹0.75 CM2** (and **-₹48.93 CM3**) because orders above ₹199 waive the ₹25–₹29 delivery fee while still incurring ~₹53 rider payout + packaging.
- **11 of 18 dark stores** are CM3-profitable (all 5 Tier-2 stores in Chennai & Coimbatore plus high-density Tier-1 stores like `DS-BLR-04` at **+₹19.94/order**), whereas nascent Tier-1 stores below ~2,100 annual sample orders (`DS-DEL-03` at **-₹40.47/order**) remain overhead-constrained.

## 2. Rain & Peak-Hour SLA Bottlenecks
- **Mumbai** exhibits the highest SLA breach rate (**62.44%**, `13.43 min` mean, `18.20 min` p90) driven by a **27.69%** rain-order share, compared to **Delhi-NCR** (**57.00%** breach rate, `12.70 min` mean).
- Under **Heavy Rain** at peak hours, total delivery time crosses **20+ minutes** as `transit_min` and `rider_wait_min` expand sharply, whereas `pick_pack_min` stays bounded near **~4.8 min**.

## 3. Coupon-Acquired Cohorts Destroy LTV
| Acquisition Channel | Avg CAC (₹) | M3 Retention | M6 Retention | 9M CM2 LTV (₹) | LTV : CAC | Payback |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Organic** | ₹45.50 | 59.64% | 35.99% | ₹663.38 | **14.58x** | Month 0 |
| **Referral** | ₹121.28 | 54.39% | 30.93% | ₹453.04 | **3.74x** | Month 1 |
| **Performance Ads** | ₹267.38 | 27.90% | 8.78% | ₹189.22 | **0.71x** | > 9M |
| **Deep-Discount Coupon** | ₹344.26 | 9.32% | 1.37% | ₹5.75 | **0.02x** | Never |

- Reallocating **50%** of `Deep-Discount Coupon` spend into **Referral** incentives and post-M1 retention nudges yields an immediate **+3x–5x** improvement in 9-month payback efficiency.

## 4. Perishable Spoilage vs. High-Margin Basket Mix
- **Fresh Produce** (`₹102,992` spoilage loss, `2,121` spoiled units) and **Dairy & Bread** (`₹92,225` spoilage loss, `6,841` stockouts) account for the bulk of inventory friction, dragging Dairy's net CM1 margin down to **15.43%**.
- **Personal Care** (`27.21%` net CM1, `₹2,961` spoilage loss) and **Instant & Frozen** (`23.99%` net CM1) are the highest-leverage margin expanders for checkout cross-sell bundles.

## 5. Raising Free-Delivery Threshold (`₹199 → ₹299`) Wins on Net Profit
- **SRM Check:** Passed (`p = 0.2272`, 4,054 Control vs 3,946 Treatment sessions).
- **Trade-off:** Conversion slipped slightly by **-1.90 percentage points** (`68.45%` → `66.55%`, `p = 0.0693`), while converted AOV jumped **+₹69.15** (`₹465.22` → `₹534.37`, `p < 0.0001`).
- **Net Impact:** **CM2 per session rose +₹9.16** (`₹37.88` → `₹47.04`, 95% CI `[₹7.48, ₹10.83]`, `p < 0.0001`)—a **+24.2%** unit-profit gain justifying rollout in Tier-1 dense zones.
