-- 03_sla_bottlenecks.sql
-- Delivery SLA decomposition by weather condition and peak-hour load.
SELECT
    weather_condition,
    is_peak_hour,
    COUNT(order_id) AS total_orders,
    ROUND(AVG(pick_pack_min), 2) AS avg_pick_pack_min,
    ROUND(AVG(rider_wait_min), 2) AS avg_rider_wait_min,
    ROUND(AVG(transit_min), 2) AS avg_transit_min,
    ROUND(AVG(total_delivery_min), 2) AS avg_total_delivery_min,
    ROUND(QUANTILE_CONT(total_delivery_min, 0.90), 2) AS p90_delivery_min,
    ROUND(100.0 * AVG(CAST(sla_breached AS DOUBLE)), 2) AS sla_breach_pct
FROM orders
GROUP BY 1, 2
ORDER BY avg_total_delivery_min DESC;
