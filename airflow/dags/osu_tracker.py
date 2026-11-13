from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG
from datetime import datetime, timezone

with DAG(
    dag_id="osu_tracker",
    schedule="0 12 * * *",
    start_date=datetime(2026, 11, 11, tzinfo=timezone.utc),
    catchup=False,
    max_active_runs=1,
):
    BashOperator(
        task_id="actualizar_jugadores_seguidos",
        bash_command="/opt/airflow/tracker-venv/bin/python run_tracked.py",
        cwd="/opt/osu-tracker",
    )