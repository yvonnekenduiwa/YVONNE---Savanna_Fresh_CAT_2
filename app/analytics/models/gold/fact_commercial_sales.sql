-- description: SYNTHETIC daily sales fact with product, branch and point-in-time supplier keys, carrying both Gross Profit definitions.
-- materialization: upsert
-- natural_key: sale_date, branch_id, product_id
SELECT
    s.sale_date,
    dd.date_key,
    s.branch_id,
    s.product_id,
    br.branch_key,
    p.product_key,
    sup.supplier_key,
    s.units,
    s.revenue,
    s.cogs,
    s.gross_profit_commercial,
    s.logistics_cost_allocated,
    s.spoilage_value,
    s.gross_profit_finance
FROM stg_commercial_sales s
LEFT JOIN dim_date dd ON dd.date = s.sale_date
LEFT JOIN dim_branch br ON br.branch_id = s.branch_id
LEFT JOIN dim_product p ON p.product_id = s.product_id
LEFT JOIN dim_supplier sup
       ON sup.supplier_id = s.supplier_id
      AND s.sale_date >= sup.valid_from
      AND (sup.valid_to IS NULL OR s.sale_date < sup.valid_to)
