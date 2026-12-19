"""Optional Airflow 2.10 DAG for a preconfigured Linux worker."""
from datetime import datetime, timezone

from airflow import DAG
from airflow.operators.bash import BashOperator

with DAG('urbanpulse_daily', start_date=datetime(2025, 1, 1, tzinfo=timezone.utc),
         schedule='0 11 * * *', catchup=False, max_active_runs=1) as dag:
    refresh = BashOperator(
        task_id='collect_validate_load_and_score',
        bash_command='cd "$URBANPULSE_HOME" && .venv/bin/python refresh.py',
        retries=1,
    )
    check = BashOperator(
        task_id='validate_snapshot',
        bash_command='cd "$URBANPULSE_HOME" && .venv/bin/python -m unittest discover -s tests',
    )
    refresh >> check
