CREATE TABLE IF NOT EXISTS player_daily_stats (
    user_id BIGINT NOT NULL REFERENCES players(user_id),
    mode TEXT NOT NULL DEFAULT 'osu' CHECK (mode = 'osu'),
    snapshot_date DATE NOT NULL,
    pp DOUBLE PRECISION NOT NULL CHECK (pp >= 0),
    global_rank BIGINT CHECK (global_rank > 0),
    country_rank BIGINT CHECK (country_rank > 0),
    accuracy DOUBLE PRECISION NOT NULL
        CHECK (accuracy BETWEEN 0 AND 100),
    play_count BIGINT NOT NULL CHECK (play_count >= 0),
    play_time_seconds BIGINT NOT NULL CHECK (play_time_seconds >= 0),
    extracted_at TIMESTAMPTZ NOT NULL,

    PRIMARY KEY (user_id, mode, snapshot_date)
);