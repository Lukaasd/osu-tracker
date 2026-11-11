CREATE OR REPLACE VIEW vw_player_top_scores_history AS
SELECT
    t.user_id,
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
FROM player_top_scores_daily AS t
JOIN scores AS s
    ON s.score_id = t.score_id
JOIN beatmaps AS b
    ON b.beatmap_id = s.beatmap_id;