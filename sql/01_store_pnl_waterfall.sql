-- 01_store_pnl_waterfall.sql
-- Store-level unit economics P&L waterfall across cities and store tiers.
SELECT
    ds.store_id,
    ds.city,
    ds.city_tier,
    ds.zone_type,
    ds.store_age_months,
    COUNT(o.order_id) AS total_orders,
    ROUND(AVG(o.gmv_mrp), 2) AS avg_gmv_mrp,
    ROUND(AVG(o.net_item_revenue), 2) AS avg_aov,
    ROUND(AVG(o.net_revenue), 2) AS avg_net_revenue,
    ROUND(AVG(o.cm1), 2) AS avg_cm1,
    ROUND(AVG(o.cm2), 2) AS avg_cm2,
    ROUND(AVG(o.cm3), 2) AS avg_cm3,
    ROUND(SUM(o.cm2), 2) AS total_cm2_inr,
    ROUND(SUM(o.cm3), 2) AS total_cm3_inr,
    ROUND(100.0 * AVG(o.cm1) / NULLIF(AVG(o.net_revenue), 0), 2) AS cm1_pct,
    ROUND(100.0 * AVG(o.cm2) / NULLIF(AVG(o.net_revenue), 0), 2) AS cm2_pct,
    ROUND(100.0 * AVG(o.cm3) / NULLIF(AVG(o.net_revenue), 0), 2) AS cm3_pct
FROM orders o
JOIN dark_stores ds ON o.store_id = ds.store_id
GROUP BY 1, 2, 3, 4, 5
ORDER BY total_cm3_inr DESC;
