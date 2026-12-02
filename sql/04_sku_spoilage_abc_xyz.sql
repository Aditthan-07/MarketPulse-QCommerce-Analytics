-- 04_sku_spoilage_abc_xyz.sql
-- Category-level gross margin vs perishable spoilage and stockout friction.
WITH item_totals AS (
    SELECT
        s.category,
        SUM(oi.quantity) AS units_sold,
        ROUND(SUM(oi.line_net_revenue), 2) AS net_sales_inr,
        ROUND(SUM(oi.line_cogs), 2) AS total_cogs_inr,
        ROUND(SUM(oi.line_spoilage_alloc), 2) AS allocated_spoilage_inr,
        ROUND(SUM(oi.line_net_revenue - oi.line_cogs - oi.line_spoilage_alloc), 2) AS category_cm1_inr
    FROM order_items oi
    JOIN skus s ON oi.sku_id = s.sku_id
    GROUP BY 1
),
inv_totals AS (
    SELECT
        category,
        SUM(spoiled_units) AS total_spoiled_units,
        SUM(stockout_events) AS total_stockouts,
        ROUND(SUM(spoilage_loss_inr), 2) AS recorded_spoilage_loss_inr
    FROM store_inventory_daily
    GROUP BY 1
)
SELECT
    it.category,
    it.units_sold,
    it.net_sales_inr,
    it.total_cogs_inr,
    it.allocated_spoilage_inr,
    it.category_cm1_inr,
    ROUND(100.0 * it.category_cm1_inr / NULLIF(it.net_sales_inr, 0), 2) AS net_cm1_margin_pct,
    iv.total_spoiled_units,
    iv.total_stockouts,
    iv.recorded_spoilage_loss_inr
FROM item_totals it
JOIN inv_totals iv ON it.category = iv.category
ORDER BY net_sales_inr DESC;
