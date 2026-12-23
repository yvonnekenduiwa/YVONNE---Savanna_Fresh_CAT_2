-- description: Branch dimension with a deterministic surrogate key (row_number over branch_id).
-- materialization: upsert
-- natural_key: branch_id
SELECT
    ROW_NUMBER() OVER (ORDER BY branch_id) AS branch_key,
    branch_id,
    branch_name,
    city
FROM brz_branches
