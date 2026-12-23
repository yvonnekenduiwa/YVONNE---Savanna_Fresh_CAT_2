-- description: Product master from the SYNTHETIC reference data.
-- materialization: upsert
-- natural_key: product_id
SELECT product_id, product_name, category, supplier_id, unit_cost, unit_price
FROM ref_products
