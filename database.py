import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv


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
        INSERT INTO players (user_id, username, country_code, mode)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (user_id)
        DO UPDATE SET
            username = EXCLUDED.username,
            country_code = EXCLUDED.country_code,
            mode = EXCLUDED.mode,
            updated_at = CURRENT_TIMESTAMP;
    """

    values = (
        profile["id"],
        profile["username"],
        profile["country_code"],
        "osu",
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