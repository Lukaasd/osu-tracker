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


def upsert_player(profile):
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

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, values)