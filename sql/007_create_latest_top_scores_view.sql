CREATE OR REPLACE VIEW vw_player_latest_top_scores AS
WITH latest_snapshot AS (
    SELECT
        user_id,
        mode,
        MAX(snapshot_date) AS snapshot_date
    FROM player_top_scores_daily
    GROUP BY user_id, mode
)
SELECT
    t.user_id,
    p.username,
    t.mode,
    t.snapshot_date,
    t.position,
    t.score_id,
    s.beatmap_id,
    b.artist,
    b.title,
    b.difficulty_name,
    t.pp_at_capture AS pp,
    ROUND((s.accuracy_ratio * 100)::numeric, 2) AS accuracy_percent,
    s.mods,
    t.extracted_at
FROM latest_snapshot AS latest
JOIN player_top_scores_daily AS t
    USING (user_id, mode, snapshot_date)
JOIN players AS p
    ON p.user_id = t.user_id
JOIN scores AS s
    ON s.score_id = t.score_id
JOIN beatmaps AS b
    ON b.beatmap_id = s.beatmap_id;