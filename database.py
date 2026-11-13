import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from psycopg.types.json import Jsonb


load_dotenv(Path(__file__).resolve().parent / ".env")


def get_connection():
    return psycopg.connect(
        host=os.environ["POSTGRES_HOST"],
        port=int(os.environ["POSTGRES_PORT"]),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        connect_timeout=10,
    )


def upsert_player(connection, profile):
    query = """
        INSERT INTO players (user_id, username, country_code, mode, avatar_url)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (user_id)
        DO UPDATE SET
            username = EXCLUDED.username,
            country_code = EXCLUDED.country_code,
            mode = EXCLUDED.mode,
            avatar_url = COALESCE(EXCLUDED.avatar_url, players.avatar_url),
            updated_at = CURRENT_TIMESTAMP;
    """

    values = (
        profile["id"],
        profile["username"],
        profile["country_code"],
        "osu",
        profile.get("avatar_url"),
    )

    with connection.cursor() as cursor:
        cursor.execute(query, values)    

def upsert_daily_stats(connection, profile, extracted_at):
    statistics = profile.get("statistics")

    if not statistics:
        raise ValueError("El perfil no tiene estadísticas de osu!standard.")

    query = """
        INSERT INTO player_daily_stats (
            user_id,
            mode,
            snapshot_date,
            pp,
            global_rank,
            country_rank,
            accuracy,
            play_count,
            play_time_seconds,
            extracted_at
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (user_id, mode, snapshot_date)
        DO UPDATE SET
            pp = EXCLUDED.pp,
            global_rank = EXCLUDED.global_rank,
            country_rank = EXCLUDED.country_rank,
            accuracy = EXCLUDED.accuracy,
            play_count = EXCLUDED.play_count,
            play_time_seconds = EXCLUDED.play_time_seconds,
            extracted_at = EXCLUDED.extracted_at
        WHERE EXCLUDED.extracted_at > player_daily_stats.extracted_at;
    """

    values = (
        profile["id"],
        "osu",
        extracted_at.date(),
        statistics["pp"],
        statistics.get("global_rank"),
        statistics.get("country_rank"),
        statistics["hit_accuracy"],
        statistics["play_count"],
        statistics["play_time"],
        extracted_at,
    )

    with connection.cursor() as cursor:
        cursor.execute(query, values)



def upsert_beatmap(connection, beatmap, beatmapset, fetched_at):
    if beatmap["mode"] != "osu":
        raise ValueError("La carga solo admite mapas de osu!standard.")

    if beatmap["beatmapset_id"] != beatmapset["id"]:
        raise ValueError("El mapa y su conjunto tienen IDs incompatibles.")

    query = """
        INSERT INTO beatmaps (
            beatmap_id,
            beatmapset_id,
            mode,
            artist,
            title,
            difficulty_name,
            mapper_username,
            status,
            star_rating,
            bpm,
            total_length_seconds,
            fetched_at
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (beatmap_id)
        DO UPDATE SET
            beatmapset_id = EXCLUDED.beatmapset_id,
            mode = EXCLUDED.mode,
            artist = EXCLUDED.artist,
            title = EXCLUDED.title,
            difficulty_name = EXCLUDED.difficulty_name,
            mapper_username = EXCLUDED.mapper_username,
            status = EXCLUDED.status,
            star_rating = EXCLUDED.star_rating,
            bpm = EXCLUDED.bpm,
            total_length_seconds = EXCLUDED.total_length_seconds,
            fetched_at = EXCLUDED.fetched_at
        WHERE EXCLUDED.fetched_at > beatmaps.fetched_at;
    """

    values = (
        beatmap["id"],
        beatmap["beatmapset_id"],
        beatmap["mode"],
        beatmapset["artist"],
        beatmapset["title"],
        beatmap["version"],
        beatmapset.get("creator"),
        beatmap["status"],
        beatmap["difficulty_rating"],
        beatmap.get("bpm"),
        beatmap["total_length"],
        fetched_at,
    )

    with connection.cursor() as cursor:
        cursor.execute(query, values)



def upsert_score(connection, score, fetched_at):
    if score["mode"] != "osu":
        raise ValueError("La carga solo admite puntuaciones de osu!standard.")

    query = """
        INSERT INTO scores (
            score_id,
            user_id,
            beatmap_id,
            mode,
            pp,
            accuracy_ratio,
            score_value,
            max_combo,
            grade,
            passed,
            played_at,
            mods,
            hit_statistics,
            fetched_at
        )
        VALUES (
            %s, %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s, %s, %s
        )
        ON CONFLICT (score_id)
        DO UPDATE SET
            pp = EXCLUDED.pp,
            accuracy_ratio = EXCLUDED.accuracy_ratio,
            score_value = EXCLUDED.score_value,
            max_combo = EXCLUDED.max_combo,
            grade = EXCLUDED.grade,
            passed = EXCLUDED.passed,
            mods = EXCLUDED.mods,
            hit_statistics = EXCLUDED.hit_statistics,
            fetched_at = EXCLUDED.fetched_at
        WHERE EXCLUDED.fetched_at > scores.fetched_at;
    """

    values = (
        score["id"],
        score["user_id"],
        score["beatmap"]["id"],
        score["mode"],
        score.get("pp"),
        score["accuracy"],
        score["score"],
        score["max_combo"],
        score["rank"],
        score["passed"],
        score["created_at"],
        Jsonb(score["mods"]),
        Jsonb(score["statistics"]),
        fetched_at,
    )

    with connection.cursor() as cursor:
        cursor.execute(query, values)


def replace_daily_top(connection, scores, user_id, extracted_at):
    if not scores:
        return False

    score_ids = set()

    for score in scores:
        if score["user_id"] != user_id or score["mode"] != "osu":
            raise ValueError("El archivo contiene otro jugador o modalidad.")

        if score["id"] in score_ids:
            raise ValueError("El archivo contiene puntuaciones repetidas.")

        score_ids.add(score["id"])

    snapshot_date = extracted_at.date()

    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT user_id FROM players WHERE user_id = %s FOR UPDATE;",
            (user_id,),
        )

        if cursor.fetchone() is None:
            raise ValueError("El jugador debe existir en players.")

        cursor.execute(
            """
            SELECT MAX(extracted_at)
            FROM player_top_scores_daily
            WHERE user_id = %s
              AND mode = 'osu'
              AND snapshot_date = %s;
            """,
            (user_id, snapshot_date),
        )
        latest_capture = cursor.fetchone()[0]

        if latest_capture is not None and latest_capture >= extracted_at:
            return False

        cursor.execute(
            """
            DELETE FROM player_top_scores_daily
            WHERE user_id = %s
              AND mode = 'osu'
              AND snapshot_date = %s;
            """,
            (user_id, snapshot_date),
        )

        rows = [
            (
                user_id,
                "osu",
                snapshot_date,
                position,
                score["id"],
                score.get("pp"),
                extracted_at,
            )
            for position, score in enumerate(scores, start=1)
        ]

        cursor.executemany(
            """
            INSERT INTO player_top_scores_daily (
                user_id,
                mode,
                snapshot_date,
                position,
                score_id,
                pp_at_capture,
                extracted_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s);
            """,
            rows,
        )

    return True

def get_tracked_players():
    query = """
        SELECT user_id, username
        FROM players
        WHERE is_tracked = TRUE
          AND mode = 'osu'
        ORDER BY user_id;
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query)
            return cursor.fetchall()