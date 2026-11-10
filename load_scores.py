import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from database import (
    get_connection,
    replace_daily_top,
    upsert_beatmap,
    upsert_score,
)


def load_scores(file_path):
    user_id_text, timestamp = file_path.stem.split("_best_", maxsplit=1)
    user_id = int(user_id_text)

    fetched_at = datetime.strptime(
        timestamp,
        "%Y%m%dT%H%M%S%fZ",
    ).replace(tzinfo=timezone.utc)

    with file_path.open(encoding="utf-8") as file:
        scores = json.load(file)

    if not isinstance(scores, list):
        raise ValueError("El archivo debe contener una lista de jugadas.")

    score_ids = set()

    with get_connection() as connection:
        for score in scores:
            upsert_beatmap(
                connection,
                score["beatmap"],
                score["beatmapset"],
                fetched_at,
            )
            upsert_score(connection, score, fetched_at)
            score_ids.add(score["id"])

        replace_daily_top(connection, scores, user_id, fetched_at)

    return len(score_ids)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Carga mapas y puntuaciones desde un JSON raw."
    )
    parser.add_argument("file", type=Path, help="Ruta del archivo JSON.")
    args = parser.parse_args()

    count = load_scores(args.file)
    print(f"Carga completada: {count} puntuaciones únicas procesadas.")