CREATE TABLE IF NOT EXISTS scores (
    score_id BIGINT PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES players(user_id),
    beatmap_id BIGINT NOT NULL REFERENCES beatmaps(beatmap_id),
    mode TEXT NOT NULL CHECK (mode = 'osu'),
    pp DOUBLE PRECISION CHECK (pp >= 0),
    accuracy_ratio DOUBLE PRECISION NOT NULL
        CHECK (accuracy_ratio BETWEEN 0 AND 1),
    score_value BIGINT NOT NULL CHECK (score_value >= 0),
    max_combo INTEGER NOT NULL CHECK (max_combo >= 0),
    grade TEXT NOT NULL,
    passed BOOLEAN NOT NULL,
    played_at TIMESTAMPTZ NOT NULL,
    mods JSONB NOT NULL CHECK (jsonb_typeof(mods) = 'array'),
    hit_statistics JSONB NOT NULL
        CHECK (jsonb_typeof(hit_statistics) = 'object'),
    fetched_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_scores_user_played_at
    ON scores (user_id, played_at DESC);

CREATE INDEX IF NOT EXISTS idx_scores_beatmap_id
    ON scores (beatmap_id);