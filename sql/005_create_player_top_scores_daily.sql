CREATE TABLE IF NOT EXISTS player_top_scores_daily (
    user_id BIGINT NOT NULL REFERENCES players(user_id),
    mode TEXT NOT NULL CHECK (mode = 'osu'),
    snapshot_date DATE NOT NULL,
    position INTEGER NOT NULL CHECK (position > 0),
    score_id BIGINT NOT NULL REFERENCES scores(score_id),
    pp_at_capture DOUBLE PRECISION CHECK (pp_at_capture >= 0),
    extracted_at TIMESTAMPTZ NOT NULL,

    PRIMARY KEY (user_id, mode, snapshot_date, position),

    UNIQUE (user_id, mode, snapshot_date, score_id)
);