import json
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from threading import Lock

import altair as alt
import psycopg
import requests
import streamlit as st
from psycopg.rows import dict_row

from database import get_connection
from osu_client import get_access_token, process_player


st.set_page_config(page_title="osu! Tracker", layout="wide")

RANK_COLOR = "#E878A5"


def get_player(user_id):
    query = """
        SELECT v.username, v.country_code, v.pp, v.global_rank,
               v.accuracy_percent, v.is_tracked, p.avatar_url
        FROM vw_player_latest_stats AS v
        JOIN players AS p ON p.user_id = v.user_id
        WHERE v.user_id = %s AND v.mode = 'osu';
    """

    with get_connection() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(query, (user_id,))
            return cursor.fetchone()

def set_player_tracking(user_id, is_tracked):
    query = """
        UPDATE players
        SET is_tracked = %s
        WHERE user_id = %s AND mode = 'osu';
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (is_tracked, user_id))


def get_tracked_profiles():
    query = """
        SELECT v.user_id, v.username, v.pp, v.global_rank,
               v.extracted_at, p.avatar_url
        FROM vw_player_latest_stats AS v
        JOIN players AS p ON p.user_id = v.user_id
        WHERE v.is_tracked = TRUE
          AND v.mode = 'osu'
        ORDER BY lower(v.username), v.user_id;
    """

    with get_connection() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(query)
            return cursor.fetchall()


@st.cache_resource(show_spinner=False)
def get_profile_import_lock():
    return Lock()


def load_player(user_id, refresh=False):
    lock = get_profile_import_lock()

    if not lock.acquire(blocking=not refresh):
        st.info("Ya hay una carga en curso. Volvé a intentar cuando termine.")
        return False

    try:
        if refresh or get_player(user_id) is None:
            with st.spinner("Consultando osu! y guardando el perfil…"):
                token = get_access_token()
                process_player(user_id, token)

        return True

    except requests.HTTPError as error:
        response = error.response
        status = response.status_code if response is not None else None
        profile_url = f"https://osu.ppy.sh/api/v2/users/{user_id}/osu"

        if status == 404 and response.url == profile_url:
            st.error("osu! no encontró un jugador con ese ID.")
        elif status == 429:
            st.warning("osu! limitó las consultas. Esperá y volvé a intentar.")
        elif status is not None:
            st.error(f"osu! devolvió un error HTTP {status}.")
        else:
            st.error("No se pudo completar la consulta a osu!.")

    except requests.RequestException:
        st.error("No se pudo conectar con osu!. Volvé a intentar.")

    except psycopg.Error:
        st.error("No se pudo consultar o guardar el perfil en PostgreSQL.")

    except (OSError, ValueError, KeyError):
        st.error("No se pudo completar la carga. Revisá la configuración y los archivos locales.")

    finally:
        lock.release()

    return False


def get_top_dates(user_id):
    query = """
        SELECT DISTINCT snapshot_date
        FROM player_top_scores_daily
        WHERE user_id = %s AND mode = 'osu'
        ORDER BY snapshot_date DESC;
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (user_id,))
            return [row[0] for row in cursor.fetchall()]


def get_top_scores(user_id, snapshot_date):
    query = """
        SELECT h.beatmap_id, h.artist, h.title,
               h.difficulty_name, h.mods, h.accuracy_percent, h.pp,
               s.grade, s.played_at
        FROM vw_player_top_scores_history AS h
        JOIN scores AS s ON s.score_id = h.score_id
        WHERE h.user_id = %s
          AND h.mode = 'osu'
          AND h.snapshot_date = %s
        ORDER BY h.position;
    """

    with get_connection() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(query, (user_id, snapshot_date))
            return cursor.fetchall()


def get_osu_rank_history(user_id):
    raw_dir = Path(__file__).resolve().parent / "data" / "raw" / "users"
    latest_file = max(
        raw_dir.glob(f"*/{user_id}_*.json"),
        key=lambda path: path.name,
        default=None,
    )

    if latest_file is None:
        return [], None

    with latest_file.open(encoding="utf-8") as file:
        profile = json.load(file)

    history = profile.get("rank_history") or {}
    ranks = history.get("data") or []

    timestamp = latest_file.stem.split("_", maxsplit=1)[1]
    captured_at = datetime.strptime(
        timestamp, "%Y%m%dT%H%M%S%fZ"
    ).replace(tzinfo=timezone.utc)

    latest_day = len(ranks) - 1
    points = [
        {
            "dia": index - latest_day,
            "ranking": rank if rank and rank > 0 else None,
        }
        for index, rank in enumerate(ranks)
    ]

    return points, captured_at


def render_search():
    st.html("""
        <style>
        [data-testid="stAppViewContainer"]:has(.st-key-search_home) {
            background-image:
                radial-gradient(circle at 12% 43%,
                    transparent 61px, #e878a52e 62px 64px,
                    transparent 65px 105px, #e878a51c 106px 108px,
                    transparent 109px),
                radial-gradient(circle at 87% 62%,
                    transparent 78px, #e878a52e 79px 81px,
                    transparent 82px 130px, #e878a51c 131px 133px,
                    transparent 134px),
                radial-gradient(circle at 26% 82%,
                    transparent 28px, #e878a522 29px 31px,
                    transparent 32px),
                repeating-linear-gradient(135deg,
                    #e878a509 0 1px, transparent 1px 6px),
                radial-gradient(ellipse at 50% 36%,
                    #a9346626 0%, transparent 65%);
        }

        .st-key-search_home {
            padding-top: clamp(2rem, 10vh, 8rem);
        }

        .st-key-search_home h1 {
            font-size: clamp(2.5rem, 5vw, 4rem);
        }

        .st-key-search_home [data-testid="stForm"] {
            background-color: #2b2129;
            padding: clamp(1rem, 3vw, 2rem);
        }
        </style>
    """)

    with st.container(horizontal_alignment="center"):
        with st.container(width=680, key="search_home"):
            st.title("osu! Tracker")

            with st.form("search_player"):
                player_id_text = st.text_input(
                    "ID del jugador",
                    placeholder="Ej. 10135345",
                    max_chars=19,
                )
                submitted = st.form_submit_button(
                    "Buscar", type="primary", width="stretch"
                )

            if not submitted:
                return

            player_id_text = player_id_text.strip()

            if not player_id_text.isdecimal():
                st.error("Ingresá un ID numérico.")
                return

            player_id = int(player_id_text)

            if not 0 < player_id <= 2**63 - 1:
                st.error("Ingresá un ID válido.")
                return

            if not load_player(player_id):
                return

            st.session_state["player_id"] = player_id
            st.rerun()


def render_rank_chart(user_id):
    rank_history, captured_at = get_osu_rank_history(user_id)

    with st.container(
        horizontal=True,
        horizontal_alignment="distribute",
        vertical_alignment="center",
    ):
        st.subheader("Evolución del ranking global", anchor=False, width="content")

        if captured_at is not None:
            st.caption(
                f"Última captura · {captured_at:%d/%m/%Y %H:%M} UTC",
                width="content",
            )

    if sum(point["ranking"] is not None for point in rank_history) < 2:
        st.info("Este jugador todavía no tiene suficiente historial de ranking.")
        return

    hover = alt.selection_point(
        fields=["dia"],
        nearest=True,
        on="pointerover",
        clear="pointerout",
        empty=False,
    )

    base = alt.Chart(alt.Data(values=rank_history)).encode(
        x=alt.X(
            "dia:Q",
            title="Días respecto al dato más reciente",
            axis=alt.Axis(grid=False, tickCount=7),
        ),
        y=alt.Y(
            "ranking:Q",
            title="Ranking global",
            scale=alt.Scale(reverse=True, zero=False),
            axis=alt.Axis(format=",d", tickCount=5, gridOpacity=0.18),
        ),
    )

    line = base.mark_line(color=RANK_COLOR, strokeWidth=2)

    hover_point = (
        base.mark_circle(color=RANK_COLOR, size=48)
        .encode(
            opacity=alt.condition(hover, alt.value(1), alt.value(0)),
            tooltip=[
                alt.Tooltip("dia:Q", title="Día relativo", format="d"),
                alt.Tooltip("ranking:Q", title="Ranking global", format=",d"),
            ],
        )
        .add_params(hover)
    )

    chart = (line + hover_point).properties(height=260)
    st.altair_chart(chart, width="stretch")


def render_score_row(score):
    mods = [
        mod.get("acronym", "") if isinstance(mod, dict) else mod
        for mod in score["mods"]
    ]
    mods_text = " + ".join(mod for mod in mods if mod)
    details = [
        score["difficulty_name"],
        mods_text,
        score["played_at"].astimezone(timezone.utc).strftime("%d/%m/%Y"),
    ]
    details_text = " · ".join(part for part in details if part)
    pp_text = f"{score['pp']:.2f} PP" if score["pp"] is not None else "—"
    beatmap_id = int(score["beatmap_id"])

    grade = score["grade"]
    grade_class = {
        "A": "grade-a",
        "S": "grade-s",
        "SH": "grade-s",
        "SS": "grade-ss",
        "X": "grade-ss",
        "XH": "grade-ss",
    }.get(grade, "")

    return f"""
        <li class="osu-score-row">
            <span class="osu-score-grade {grade_class}">
                {escape(grade)}
            </span>
            <div class="osu-score-map">
                <a href="https://osu.ppy.sh/beatmaps/{beatmap_id}"
                   target="_blank" rel="noopener noreferrer">
                    {escape(score["title"])}
                </a>
                <span> · {escape(score["artist"])}</span>
                <div class="osu-score-detail">{escape(details_text)}</div>
            </div>
            <div class="osu-score-result">
                <span>{score["accuracy_percent"]:.2f} %</span>
                <strong>{pp_text}</strong>
            </div>
        </li>
    """


def render_top_scores(user_id):
    st.subheader("Mejores jugadas", anchor=False)
    dates = get_top_dates(user_id)

    if not dates:
        st.info("Este jugador todavía no tiene mejores jugadas guardadas.")
        return

    snapshot_date = st.selectbox(
        "Fecha de captura (UTC)",
        dates,
        format_func=lambda day: day.strftime("%d/%m/%Y"),
        key=f"top_date_{user_id}",
    )
    scores = get_top_scores(user_id, snapshot_date)

    capture = (user_id, snapshot_date)
    show_all = st.session_state.get("expanded_top") == capture
    visible_scores = scores if show_all else scores[:5]
    rows = "".join(render_score_row(score) for score in visible_scores)

    st.html(f"""
        <style>
        ol.osu-score-list {{
            list-style: none;
            margin: 0;
            padding-inline-start: 0 !important;
        }}

        .osu-score-grade.grade-a {{
            background: #354a2b;
            color: #cce9ad;
        }}

        .osu-score-grade.grade-s {{
            background: #25464d;
            color: #b7e7ed;
        }}

        .osu-score-grade.grade-ss {{
            background: #514127;
            color: #f6dfa6;
        }}
        .osu-score-row {{
            display: flex;
            align-items: center;
            gap: .85rem;
            margin-bottom: .35rem;
            padding: .75rem 1rem;
            border-radius: 8px;
            background: #332631;
        }}
        .osu-score-grade {{
            flex: 0 0 2.3rem;
            padding: .2rem 0;
            border-radius: 6px;
            background: #513648;
            text-align: center;
            font-weight: 700;
        }}
        .osu-score-map {{
            flex: 1;
            min-width: 0;
            overflow-wrap: anywhere;
        }}
        .osu-score-map a {{
            color: #f6edf3;
            font-weight: 700;
        }}
        .osu-score-map a:focus-visible {{
            outline: 2px solid #e878a5;
            outline-offset: 3px;
        }}
        .osu-score-detail {{
            color: #d2becb;
            font-size: .85rem;
        }}
        .osu-score-result {{
            display: flex;
            flex-wrap: wrap;
            justify-content: flex-end;
            gap: .25rem 1rem;
            text-align: right;
            font-variant-numeric: tabular-nums;
        }}
        .osu-score-result strong {{
            color: #e878a5;
            white-space: nowrap;
        }}
        @media (max-width: 560px) {{
            .osu-score-row {{
                flex-wrap: wrap;
            }}
            .osu-score-map {{
                flex-basis: calc(100% - 3.15rem);
            }}
            .osu-score-result {{
                margin-left: auto;
            }}
        }}
        </style>
        <ol class="osu-score-list">{rows}</ol>
    """)

    if len(scores) > 5:
        label = "Mostrar menos" if show_all else f"Ver las {len(scores)} jugadas"

        if st.button(label, key=f"expand_top_{user_id}"):
            st.session_state["expanded_top"] = None if show_all else capture
            st.rerun()


def render_profile(user_id):
    st.html("""
        <style>
        [data-testid="stAppViewContainer"]:has(.st-key-profile_card) {
            background-image:
                linear-gradient(to right, transparent, #211b20),
                linear-gradient(to left, transparent, #211b20),
                repeating-linear-gradient(
                    to bottom, transparent 0 34px, #e878a512 34px 35px,
                    transparent 35px 54px
                ),
                repeating-linear-gradient(
                    to bottom, transparent 0 34px, #e878a512 34px 35px,
                    transparent 35px 54px
                );
            background-size: 18vw 100%;
            background-position: left top, right top, left top, right top;
            background-repeat: no-repeat;
        }

        .st-key-profile_card .st-key-profile_rank_metric [data-testid="stMetric"] {
            border-color: #a95a82;
        }

        .st-key-profile_chart,
        .st-key-profile_card {
            background-color: #2b2129;
        }

        .st-key-profile_identity {
            background-color: #382a35;
            border-color: #694258;
        }

        .st-key-profile_identity [data-testid="stImage"] img {
            border-radius: 50%;
            aspect-ratio: 1;
            object-fit: cover;
            box-shadow: 0 0 0 2px #e878a5;
        }

        .st-key-profile_identity h2 {
            padding: 0;
        }

        .st-key-profile_card [data-testid="stMetric"] {
            background-color: #332631;
            border-color: #644557;
        }

        .st-key-profile_card [data-testid="stMetricValue"] {
            font-variant-numeric: tabular-nums;
        }

        @media (max-width: 900px) {
            [data-testid="stAppViewContainer"]:has(.st-key-profile_card) {
                background-size: 5vw 100%;
            }
        }
        </style>
    """)

    if st.button("← Volver al buscador"):
        del st.session_state["player_id"]
        st.rerun()

    with st.container(key="profile_card", border=True, gap="small"):
        identity, actions = st.columns([4, 2], vertical_alignment="center")

        with actions:
            with st.container(horizontal=True, horizontal_alignment="right"):
                refresh_clicked = st.button(
                    "Actualizar perfil",
                    type="primary",
                    key=f"refresh_{user_id}",
                )

                if refresh_clicked and load_player(user_id, refresh=True):
                    st.success("Perfil actualizado.")

                player = get_player(user_id)

                if player is not None:
                    is_tracked = player["is_tracked"]
                    label = "Dejar de seguir" if is_tracked else "Agregar al seguimiento"

                    if st.button(label, key=f"track_{user_id}"):
                        try:
                            set_player_tracking(user_id, not is_tracked)
                        except psycopg.Error:
                            st.error("No se pudo guardar el cambio de seguimiento.")
                        else:
                            st.rerun()

        if player is None:
            st.info("Ese jugador todavía no tiene un perfil guardado en el tracker.")
            return

        with identity:
            with st.container(
                key="profile_identity",
                border=True,
                width="content",
                horizontal=True,
                vertical_alignment="center",
                gap="medium",
            ):
                if player["avatar_url"]:
                    st.image(player["avatar_url"], width=72)

                with st.container(width="content", gap="xsmall"):
                    st.header(player["username"], anchor=False)
                    st.caption(f"osu!standard · {player['country_code']}")

        pp = player["pp"]
        rank = player["global_rank"]
        accuracy = player["accuracy_percent"]

        pp_text = f"{pp:,.2f}".replace(",", " ").replace(".", ",") if pp is not None else "—"
        rank_text = f"#{rank:,}".replace(",", ".") if rank is not None else "Sin ranking"
        accuracy_text = f"{accuracy:.2f}".replace(".", ",") + " %" if accuracy is not None else "—"

        pp_col, rank_col, accuracy_col = st.columns(3)
        pp_col.metric("PP", pp_text, border=True)
        with rank_col:
            with st.container(key="profile_rank_metric"):
                st.metric("Ranking global", rank_text, border=True)
        accuracy_col.metric("Precisión", accuracy_text, border=True)

    with st.container(key="profile_chart", border=True):
        render_rank_chart(user_id)
    render_top_scores(user_id)


def open_tracked_profile(user_id):
    st.session_state["player_id"] = user_id
    st.session_state["tracker_page"] = "Perfil"


def render_tracking():
    st.header("Jugadores seguidos", anchor=False)
    players = get_tracked_profiles()

    if not players:
        st.info("Todavía no seguís a ningún jugador.")
        return

    for player in players:
        pp = player["pp"]
        rank = player["global_rank"]
        captured_at = player["extracted_at"]

        pp_text = f"{pp:.2f}".replace(".", ",") if pp is not None else "—"
        rank_text = f"#{rank:,}".replace(",", ".") if rank is not None else "—"
        capture_text = (
            captured_at.astimezone(timezone.utc).strftime("%d/%m/%Y · %H:%M UTC")
            if captured_at is not None
            else "Sin captura"
        )

        with st.container(border=True):
            identity, pp_col, rank_col, capture_col, action = st.columns(
                [3, 1.2, 1.4, 2.3, 1.4],
                vertical_alignment="center",
            )

            with identity:
                with st.container(horizontal=True, vertical_alignment="center"):
                    if player["avatar_url"]:
                        st.image(player["avatar_url"], width=44)
                    st.text(player["username"], width="content")

            pp_col.caption("PP")
            pp_col.text(pp_text)

            rank_col.caption("Ranking global")
            rank_col.text(rank_text)

            capture_col.caption("Última captura")
            capture_col.text(capture_text)

            action.button(
                "Ver perfil",
                key=f"open_tracked_{player['user_id']}",
                on_click=open_tracked_profile,
                args=(player["user_id"],),
            )


with st.container(horizontal_alignment="center"):
    with st.container(width=1160):
        page = st.radio(
            "Navegación",
            ["Perfil", "Seguimiento"],
            horizontal=True,
            key="tracker_page",
            label_visibility="collapsed",
        )

if page == "Seguimiento":
    with st.container(horizontal_alignment="center"):
        with st.container(width=1160):
            render_tracking()
else:
    player_id = st.session_state.get("player_id")

    if player_id is None:
        render_search()
    else:
        with st.container(horizontal_alignment="center"):
            with st.container(width=1160):
                render_profile(player_id)