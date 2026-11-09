import os
from pathlib import Path

import requests
from dotenv import load_dotenv

import json
from datetime import datetime, timezone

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


if __name__ == "__main__":
    try:
        user_id = os.getenv("OSU_USER_ID")

        if not user_id:
            raise ValueError("Falta OSU_USER_ID en .env")

        token = get_access_token()
        profile = get_user_profile(token, user_id)
        output_path = save_raw_profile(profile)
        print(f"Respuesta original guardada en: {output_path}")
        statistics = profile.get("statistics")

        if not statistics:
            raise ValueError("El perfil no tiene estadísticas de osu!standard.")

        print(f"Jugador: {profile['username']}")
        print(f"País: {profile['country_code']}")
        print(f"PP: {statistics['pp']}")
        print(f"Ranking global: {statistics['global_rank']}")
        print(f"Precisión: {statistics['hit_accuracy']:.2f}%")

    except requests.HTTPError as error:
        print(f"La API respondió con un error HTTP: {error.response.status_code}")
    except requests.RequestException:
        print("No se pudo conectar con osu! o se agotó el tiempo de espera.")
    except ValueError as error:
        print(error)
    except OSError as error:
        print(f"No se pudo guardar el archivo: {error}")