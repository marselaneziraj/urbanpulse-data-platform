# Optional integrations

## PostgreSQL and dbt

Start the Docker services described in the README. The database is named urban, the user is urban, and the password comes from .env. Keep .env out of Git. Use a dedicated database because every load replaces the contents of the project's tables. If running locally without Compose, set DATABASE_URL in the shell to a PostgreSQL connection URI before building. Leave it unset for SQLite.

The app bind-mounts the repository. Changes to dashboard.html and data/report.json persist on the host. To refresh a running instance, use the following command.

```bash
docker compose exec app python refresh.py
```

Set INPUT_FILE=data/live.csv.gz in .env after a successful refresh to retain the new window on the next Compose startup. The default startup rebuilds the bundled sample. Reopen the dashboard after changes. Set NYC_APP_TOKEN if the API rate-limits anonymous calls. Outside Compose, export the token directly in the shell.

The dbt job builds analytics.service_daily as a view and tests source keys, required columns and aggregate row-count reconciliation. Rerun the job after model edits. Stop services with `docker compose down`. The named database volume remains.

## Power BI Desktop

1. With PostgreSQL running and dbt built, create a blank query in Power BI Desktop. Paste the contents of [ServiceDaily.pq](../powerbi/ServiceDaily.pq) into Advanced Editor.
2. Name it **ServiceDaily**, enter the database credentials when prompted and apply the query.
3. Create one measure at a time from [measures.dax](../powerbi/measures.dax). Format Timed Closure Rate as a percentage.
4. Use service_day and Requests for a line chart, problem and Requests for ranked bars, and borough and agency as slicers. Add cards for Mean Hours and Timed Closure Rate. The measures divide summed quantities so subgroups retain the correct weights.
5. Refresh imported data after a new load. Group medians cannot be averaged to obtain a citywide median.

The included files are editable M and DAX source. A binary PBIX report is not included.

## Apache Airflow

The DAG targets an existing Airflow 2.10 Linux worker with BashOperator. Airflow is separate from the application virtual environment and the Compose services.

- Place the project on a writable worker path and install requirements.txt in its .venv using Python 3.12.
- Set URBANPULSE_HOME to the absolute project root in the worker environment. Supply DATABASE_URL and optionally NYC_APP_TOKEN through the worker's secret configuration. A containerized worker must use a reachable database hostname.
- Copy dags/urbanpulse.py into the configured DAG folder. Enable urbanpulse_daily. It runs at 11:00 UTC with catchup disabled. The first task refreshes the trailing 56 days, ending three local calendar days before today. The second runs the test suite. The dbt view reads the refreshed database directly.
- Share generated files with the serving process if running on separate machines. Avoid simultaneous manual builds.

## Verification scope

The packaged snapshot was built with SQLite. Tests covered validation, repeat loads, forecast alignment and output reconciliation. The API was exercised in-process and the dashboard controls were checked in a JavaScript DOM. The SQL schema was parsed and run in embedded PostgreSQL. A live one-day collection was also checked. Full Docker orchestration, server-based PostgreSQL loading, dbt, Airflow, Power BI Desktop and browser visual rendering were not tested in the build environment.
