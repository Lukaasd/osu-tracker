import time

import psycopg
import requests

from database import get_tracked_players
from osu_client import get_access_token, process_player


def main():
    players = get_tracked_players()

    if not players:
        print("No hay jugadores con seguimiento activo.")
        return

    token = get_access_token()
    failures = []

    print(f"Jugadores a procesar: {len(players)}")

    for position, (user_id, username) in enumerate(players):
        if position > 0:
            time.sleep(3)

        print(f"\nProcesando: {username} | ID: {user_id}")

        try:
            process_player(user_id, token)
        except (
            requests.RequestException,
            psycopg.Error,
            ValueError,
            KeyError,
            OSError,
        ) as error:
            failures.append(user_id)
            if isinstance(error, PermissionError):
                print(f"Permiso denegado para el jugador {user_id}: {error}")
            else:
                print(f"Falló el jugador {user_id}: {type(error).__name__}")

    print(
        f"\nResultado: {len(players) - len(failures)} correctos, "
        f"{len(failures)} fallidos."
    )

    if failures:
        print(f"IDs fallidos: {failures}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()