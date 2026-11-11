CREATE OR REPLACE VIEW vw_player_stats_history AS
SELECT
    user_id,
    mode,
    snapshot_date,
    pp,
    global_rank,
    country_rank,
    accuracy AS accuracy_percent,
    play_count,
    play_time_seconds,
    extracted_at
FROM player_daily_stats;