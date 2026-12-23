-- description: Conformed operator acknowledgements - one row per incident (the first acknowledgement).
-- materialization: upsert
-- natural_key: incident_id
SELECT
    incident_id,
    acknowledged_at,
    acknowledged_by,
    COALESCE(note, '') AS note
FROM brz_alert_acknowledgements
