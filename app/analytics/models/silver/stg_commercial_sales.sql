-- description: SYNTHETIC daily sales with the two formal Gross Profit definitions. Branch-day logistics and spoilage costs are split equally across that day's product rows (an explicit allocation assumption, not an actual per-product figure).
-- materialization: upsert
-- natural_key: sale_date, branch_id, product_id
WITH sales AS (
    SELECT
        s.*,
        COUNT(*) OVER (PARTITION BY s.sale_date, s.branch_id) AS product_rows
    FROM ref_daily_sales s
)
SELECT
    s.sale_date,
    s.branch_id,
    s.product_id,
    p.product_name,
    p.category,
    p.supplier_id,
    s.units,
    s.revenue,
    s.cogs,
    s.revenue - s.cogs AS gross_profit_commercial,
    COALESCE(l.logistics_cost, 0) / 30.0 / s.product_rows AS logistics_cost_allocated,
    COALESCE(sp.spoilage_value, 0) / s.product_rows AS spoilage_value,
    s.revenue - s.cogs
        - COALESCE(l.logistics_cost, 0) / 30.0 / s.product_rows
        - COALESCE(sp.spoilage_value, 0) / s.product_rows AS gross_profit_finance
FROM sales s
JOIN ref_products p ON p.product_id = s.product_id
LEFT JOIN ref_logistics_costs l
       ON l.branch_id = s.branch_id AND l.cost_month = substr(s.sale_date, 1, 7)
LEFT JOIN (
    SELECT spoilage_date, branch_id, SUM(value) AS spoilage_value
    FROM ref_spoilage_records
    GROUP BY spoilage_date, branch_id
) sp ON sp.spoilage_date = s.sale_date AND sp.branch_id = s.branch_id
