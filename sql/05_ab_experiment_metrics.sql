-- 05_ab_experiment_metrics.sql
-- Controlled checkout experiment comparing ₹199 vs ₹299 free-delivery threshold.
SELECT
    variant,
    COUNT(session_id) AS sessions,
    SUM(CAST(converted AS INTEGER)) AS conversions,
    ROUND(100.0 * AVG(CAST(converted AS DOUBLE)), 2) AS conversion_rate_pct,
    ROUND(AVG(CASE WHEN converted THEN net_item_revenue END), 2) AS avg_converted_aov,
    ROUND(AVG(CASE WHEN converted THEN delivery_fee END), 2) AS avg_delivery_fee_paid,
    ROUND(AVG(cm2_inr), 2) AS cm2_per_session_inr,
    ROUND(AVG(CASE WHEN converted THEN cm2_inr END), 2) AS cm2_per_order_inr,
    ROUND(SUM(cm2_inr), 2) AS total_cm2_inr
FROM ab_experiments
GROUP BY 1
ORDER BY 1;
