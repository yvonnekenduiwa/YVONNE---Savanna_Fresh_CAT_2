-- description: Notification attempts at attempt grain, with the recipient masked.
-- materialization: upsert
-- natural_key: notification_id
SELECT
    n.notification_id,
    n.incident_id,
    dd.date_key,
    n.channel,
    n.status,
    n.provider,
    n.recipient_masked,
    n.attempted_at,
    n.completed_at,
    n.attempt_no,
    n.delivered
FROM stg_notifications n
LEFT JOIN dim_date dd ON dd.date = substr(n.attempted_at, 1, 10)
