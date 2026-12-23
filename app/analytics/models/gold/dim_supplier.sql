-- description: Farmer/supplier dimension with SCD2 history - the dimension explicitly named in the Assignment 1 brief. Source data is SYNTHETIC.
-- materialization: scd2
-- natural_key: supplier_id
-- tracked: supplier_name, county, certification
-- effective_from: valid_from
-- surrogate_key: supplier_key
SELECT
    supplier_id,
    supplier_name,
    county,
    certification,
    valid_from
FROM stg_suppliers
