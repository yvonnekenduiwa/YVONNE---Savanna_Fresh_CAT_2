-- description: Daily alert performance from incidents and notifications. Alert precision is an approximation (confirmed incidents / delivered alert attempts on the same day); MTTA is the mean minutes from confirmation to the first acknowledgement.
-- materialization: rebuild
WITH incidents AS (
    SELECT
        substr(started_at, 1, 10) AS day,
        COUNT(*) AS incidents_opened,
        SUM(is_confirmed) AS incidents_confirmed,
        SUM(is_resolved) AS incidents_resolved,
        SUM(is_acknowledged) AS incidents_acknowledged,
        ROUND(AVG(breach_seconds), 1) AS avg_breach_seconds,
        ROUND(AVG(duration_minutes), 1) AS avg_duration_minutes,
        ROUND(AVG(CASE WHEN acknowledged_at IS NOT NULL AND confirmed_at IS NOT NULL
                       THEN (julianday(acknowledged_at) - julianday(confirmed_at)) * 1440.0 END), 1) AS avg_mtta_minutes
    FROM fact_incident
    GROUP BY 1
),
notifications AS (
    SELECT
        substr(attempted_at, 1, 10) AS day,
        COUNT(*) AS alert_attempts,
        SUM(delivered) AS alerts_delivered,
        SUM(CASE WHEN status = 'FAILED' THEN 1 ELSE 0 END) AS alerts_failed
    FROM fact_notification
    GROUP BY 1
)
SELECT
    d.date AS day,
    COALESCE(i.incidents_opened, 0) AS incidents_opened,
    COALESCE(i.incidents_confirmed, 0) AS incidents_confirmed,
    COALESCE(i.incidents_resolved, 0) AS incidents_resolved,
    COALESCE(i.incidents_acknowledged, 0) AS incidents_acknowledged,
    COALESCE(n.alert_attempts, 0) AS alert_attempts,
    COALESCE(n.alerts_delivered, 0) AS alerts_delivered,
    COALESCE(n.alerts_failed, 0) AS alerts_failed,
    i.avg_breach_seconds,
    i.avg_duration_minutes,
    i.avg_mtta_minutes,
    ROUND(1.0 * COALESCE(i.incidents_confirmed, 0) / NULLIF(n.alert_attempts, 0), 3) AS alert_precision_approx
FROM dim_date d
LEFT JOIN incidents i ON i.day = d.date
LEFT JOIN notifications n ON n.day = d.date
WHERE i.day IS NOT NULL OR n.day IS NOT NULL
