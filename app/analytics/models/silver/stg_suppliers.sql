-- description: Supplier versions from the SYNTHETIC reference data, oldest first (feeds SCD2).
-- materialization: rebuild
SELECT supplier_id, supplier_name, county, certification, valid_from, valid_to
FROM ref_suppliers
