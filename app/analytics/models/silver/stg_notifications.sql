-- description: Notification attempts with the recipient masked - a governance control, never the full phone number.
-- materialization: upsert
-- natural_key: notification_id
SELECT
    notification_id,
    incident_id,
    channel,
    status,
    provider,
    CASE
        WHEN recipient IS NULL OR recipient = '' THEN NULL
        ELSE substr(recipient, 1, 5) || '****' || substr(recipient, -3)
    END AS recipient_masked,
    attempted_at,
    completed_at,
    attempt_no,
    CASE WHEN status IN ('SENT', 'SIMULATED') THEN 1 ELSE 0 END AS delivered
FROM brz_notifications
