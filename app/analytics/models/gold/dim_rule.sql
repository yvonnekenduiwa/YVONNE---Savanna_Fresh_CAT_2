-- description: Business-alert rule versions recorded at each build (threshold, sustain period, window, lateness), with the current version flagged.
-- materialization: rebuild
SELECT
    ROW_NUMBER() OVER (ORDER BY effective_from, rule_id) AS rule_key,
    rule_id,
    temperature_threshold_c,
    breach_sustain_seconds,
    window_seconds,
    allowed_out_of_orderness_seconds,
    effective_from,
    CASE WHEN effective_from = (SELECT MAX(effective_from) FROM cfg_business_rules) THEN 1 ELSE 0 END AS is_current
FROM cfg_business_rules
