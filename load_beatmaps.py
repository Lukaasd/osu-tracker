import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from database import get_connection, upsert_beatmap


def load_beatmaps(file_path):
    timestamp = file_path.stem.split("_best_", maxsplit=1)[1]
    fetched_at = datetime.strptime(
        timestamp,
        "%Y%m%dT%H%M%S%fZ",
    ).replace(tzinfo=timezone.utc)

    with file_path.open(encoding="utf-8") as file:
        scores = json.load(file)

    if not isinstance(scores, list):
        raise ValueError("El archivo debe contener una lista de jugadas.")

    beatmap_ids = set()

    with get_connection() as connection:
        for score in scores:
            beatmap = score["beatmap"]
            beatmapset = score["beatmapset"]

            upsert_beatmap(connection, beatmap, beatmapset, fetched_at)
            beatmap_ids.add(beatmap["id"])

    return len(beatmap_ids)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Carga mapas desde un JSON raw de mejores jugadas."
    )
    parser.add_argument("file", type=Path, help="Ruta del archivo JSON.")
    args = parser.parse_args()

    count = load_beatmaps(args.file)
    print(f"Carga completada: {count} mapas únicos procesados.")