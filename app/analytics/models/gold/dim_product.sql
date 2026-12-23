-- description: Product dimension from the SYNTHETIC reference data.
-- materialization: upsert
-- natural_key: product_id
SELECT
    ROW_NUMBER() OVER (ORDER BY product_id) AS product_key,
    product_id,
    product_name,
    category,
    supplier_id,
    unit_cost,
    unit_price
FROM stg_products
