CREATE OR REPLACE VIEW vw_player_latest_stats AS
SELECT
    p.user_id,
    p.username,
    p.country_code,
    p.mode,
    p.is_tracked,
    latest.snapshot_date,
    latest.pp,
    latest.global_rank,
    latest.country_rank,
    latest.accuracy AS accuracy_percent,
    latest.extracted_at
FROM players AS p
LEFT JOIN LATERAL (
    SELECT
        d.snapshot_date,
        d.pp,
        d.global_rank,
        d.country_rank,
        d.accuracy,
        d.extracted_at
    FROM player_daily_stats AS d
    WHERE d.user_id = p.user_id
      AND d.mode = p.mode
    ORDER BY d.snapshot_date DESC
    LIMIT 1
) AS latest ON TRUE;