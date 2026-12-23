-- description: Operator acknowledgements of alerts, exactly as recorded in the operational database.
-- materialization: rebuild
SELECT * FROM src.alert_acknowledgements
