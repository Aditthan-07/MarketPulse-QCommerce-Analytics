-- 02_cohort_retention_ltv.sql
-- Monthly cohort retention and cumulative CM2 LTV vs CAC payback by acquisition channel.
WITH customer_orders AS (
    SELECT
        c.customer_id,
        c.acquisition_channel,
        c.cohort_month,
        c.cac_inr,
        o.order_month,
        (
            (CAST(SUBSTR(o.order_month, 1, 4) AS INTEGER) - CAST(SUBSTR(c.cohort_month, 1, 4) AS INTEGER)) * 12
            + (CAST(SUBSTR(o.order_month, 6, 2) AS INTEGER) - CAST(SUBSTR(c.cohort_month, 6, 2) AS INTEGER))
        ) AS month_number,
        SUM(o.cm2) AS monthly_cm2
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    GROUP BY 1, 2, 3, 4, 5, 6
),
cohort_sizes AS (
    SELECT
        acquisition_channel,
        COUNT(*) AS cohort_customers,
        ROUND(AVG(cac_inr), 2) AS avg_cac_inr
    FROM customers
    GROUP BY 1
)
SELECT
    co.acquisition_channel,
    co.month_number,
    cs.cohort_customers,
    cs.avg_cac_inr,
    COUNT(DISTINCT co.customer_id) AS active_customers,
    ROUND(100.0 * COUNT(DISTINCT co.customer_id) / cs.cohort_customers, 2) AS retention_pct,
    ROUND(SUM(co.monthly_cm2) / cs.cohort_customers, 2) AS avg_cm2_per_acquired_user
FROM customer_orders co
JOIN cohort_sizes cs ON co.acquisition_channel = cs.acquisition_channel
WHERE co.month_number >= 0 AND co.month_number <= 9
GROUP BY 1, 2, 3, 4
ORDER BY 1, 2;
