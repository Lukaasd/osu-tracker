CREATE TABLE IF NOT EXISTS beatmaps (
    beatmap_id BIGINT PRIMARY KEY,
    beatmapset_id BIGINT NOT NULL,
    mode TEXT NOT NULL CHECK (mode = 'osu'),
    artist TEXT NOT NULL,
    title TEXT NOT NULL,
    difficulty_name TEXT NOT NULL,
    mapper_username TEXT,
    status TEXT NOT NULL,
    star_rating DOUBLE PRECISION NOT NULL CHECK (star_rating >= 0),
    bpm DOUBLE PRECISION CHECK (bpm > 0),
    total_length_seconds INTEGER NOT NULL
        CHECK (total_length_seconds >= 0),
    fetched_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);