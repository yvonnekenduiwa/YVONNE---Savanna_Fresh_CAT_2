-- description: Static calendar dimension covering 2024-01-01 to 2027-12-31 (all demo data).
-- materialization: rebuild
WITH RECURSIVE dates(d) AS (
    SELECT '2024-01-01'
    UNION ALL
    SELECT date(d, '+1 day') FROM dates WHERE d < '2027-12-31'
)
SELECT
    CAST(strftime('%Y%m%d', d) AS INTEGER) AS date_key,
    d AS date,
    CAST(strftime('%Y', d) AS INTEGER) AS year,
    CAST(strftime('%m', d) AS INTEGER) AS month,
    CAST(strftime('%d', d) AS INTEGER) AS day,
    CAST(strftime('%W', d) AS INTEGER) AS week,
    CASE WHEN strftime('%w', d) IN ('0', '6') THEN 1 ELSE 0 END AS is_weekend,
    strftime('%Y-%m', d) AS year_month
FROM dates
