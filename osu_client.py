import os
from pathlib import Path

import requests
from dotenv import load_dotenv

import json
from datetime import datetime, timezone

import psycopg
from database import get_connection, upsert_player, upsert_daily_stats

from load_scores import load_scores

import argparse

load_dotenv(Path(__file__).resolve().parent / ".env")

TOKEN_URL = "https://osu.ppy.sh/oauth/token"


def get_access_token():
    client_id = os.getenv("OSU_CLIENT_ID")
    client_secret = os.getenv("OSU_CLIENT_SECRET")

    if not client_id or not client_secret:
        raise ValueError("Falta OSU_CLIENT_ID o OSU_CLIENT_SECRET en .env")

    response = requests.post(
        TOKEN_URL,
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "grant_type": "client_credentials",
            "scope": "public",
        },
        timeout=30,
    )

    response.raise_for_status()

    return response.json()["access_token"]


def get_user_profile(access_token, user_id):
    response = requests.get(
        f"https://osu.ppy.sh/api/v2/users/{user_id}/osu",
        headers={
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/json",
        },
        timeout=30,
    )

    response.raise_for_status()

    return response.json()


def save_raw_profile(profile):
    extracted_at = datetime.now(timezone.utc)
    project_dir = Path(__file__).resolve().parent

    output_dir = (
        project_dir
        / "data"
        / "raw"
        / "users"
        / extracted_at.strftime("%Y-%m-%d")
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = extracted_at.strftime("%Y%m%dT%H%M%S%fZ")
    output_path = output_dir / f"{profile['id']}_{timestamp}.json"

    with output_path.open("x", encoding="utf-8") as file:
        json.dump(profile, file, ensure_ascii=False, indent=2)

    return output_path


def get_user_best_scores(access_token, user_id, limit=20):
    response = requests.get(
        f"https://osu.ppy.sh/api/v2/users/{user_id}/scores/best",
        headers={
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/json",
        },
        params={
            "mode": "osu",
            "limit": limit,
            "legacy_only": 0,
        },
        timeout=30,
    )

    response.raise_for_status()

    return response.json()


def save_raw_scores(scores, user_id):
    extracted_at = datetime.now(timezone.utc)
    project_dir = Path(__file__).resolve().parent

    output_dir = (
        project_dir
        / "data"
        / "raw"
        / "scores"
        / extracted_at.strftime("%Y-%m-%d")
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = extracted_at.strftime("%Y%m%dT%H%M%S%fZ")
    output_path = output_dir / f"{user_id}_best_{timestamp}.json"

    with output_path.open("x", encoding="utf-8") as file:
        json.dump(scores, file, ensure_ascii=False, indent=2)

    return output_path


def positive_user_id(value):
    try:
        user_id = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(
            "El ID debe ser un número entero positivo."
        ) from None

    if user_id <= 0:
        raise argparse.ArgumentTypeError(
            "El ID debe ser un número entero positivo."
        )

    return user_id


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Extrae y carga datos de un jugador de osu!standard."
    )
    parser.add_argument(
        "--user-id",
        type=positive_user_id,
        required=True,
        help="ID del jugador que queremos consultar.",
    )
    args = parser.parse_args()

    try:
        user_id = args.user_id

        token = get_access_token()

        profile = get_user_profile(token, user_id)
        extracted_at = datetime.now(timezone.utc)        
        profile_path = save_raw_profile(profile)
        with get_connection() as connection:
            upsert_player(connection, profile)
            upsert_daily_stats(connection, profile, extracted_at)

        statistics = profile.get("statistics")

        if not statistics:
            raise ValueError("El perfil no tiene estadísticas de osu!standard.")

        print(
            "\nPERFIL — osu!standard\n"
            f"Jugador: {profile['username']} ({profile['country_code']})\n"
            f"PP: {statistics['pp']:.2f}\n"
            f"Ranking global: {statistics['global_rank']}\n"
            f"Precisión: {statistics['hit_accuracy']:.2f}%\n"
            "Jugador guardado en PostgreSQL."
        )

        scores = get_user_best_scores(token, user_id)
        scores_path = save_raw_scores(scores, user_id)

        loaded_scores = load_scores(scores_path)
        print(f"Puntuaciones procesadas en Postgre: {loaded_scores}")

        print(f"\nMEJORES JUGADAS — {len(scores)} recibidas")

        if not scores:
            print("Sin mejores jugadas disponibles en standard.")

        for position, score in enumerate(scores[:5], start=1):
            beatmapset = score.get("beatmapset") or {}
            title = beatmapset.get("title", "Mapa sin título")
            pp = score.get("pp")
            pp_text = f"{pp:.2f} PP" if pp is not None else "PP no disponibles"

            print(f"{position}. {title} | {pp_text}")

        print(
            "\nARCHIVOS RAW GUARDADOS\n"
            f"Perfil: {profile_path}\n"
            f"Jugadas: {scores_path}\n"
            "\nProceso completado correctamente."
        )

    except requests.HTTPError as error:
        print(f"La API respondió con un error HTTP: {error.response.status_code}")
    except requests.RequestException:
        print("No se pudo conectar con osu! o se agotó el tiempo de espera.")
    except psycopg.Error:
        print("Falló la operación en PostgreSQL. Revisá la conexión y la tabla.")
    except ValueError as error:
        print(error)
    except OSError as error:
        print(f"Error al acceder a los archivos: {error}")