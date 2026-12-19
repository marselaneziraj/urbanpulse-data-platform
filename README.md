![UrbanPulse — Daily NYC 311 request volume from April 4 through May 29, 2025](docs/overview.svg)

# UrbanPulse | NYC 311 Service Analytics

UrbanPulse turns **520,771 public service requests** into a borough-level dashboard, a seven-day demand forecast and estimates of time to case closure. The project covers the full workflow from collecting NYC Open Data records to validating them in SQL and serving results through FastAPI.

**[Quick start](#quick-start) · [Findings](#what-the-data-shows) · [Model evaluation](#model-evaluation) · [Architecture](#architecture) · [Reproduce the analysis](#reproduce-the-analysis)**

| Coverage | Agencies | Problem types | Records mapped |
| --- | ---: | ---: | ---: |
| April 4 – May 29, 2025 | 14 | 177 | 511,629 of 520,771 |

## Quick start

Download and extract the repository, then open **`dashboard.html`** in a browser. On Windows, you can also double-click **`start.bat`**. The dashboard includes its own data and runs offline without Python, Docker or an API key.

Try switching from **Citywide** to **Bronx** to see how the leading problem changes. Hover over the map to inspect local counts, select a problem under **Time to closure**, or use **Export daily CSV** to compare recorded and forecast demand.

> The included dashboard shows a historical snapshot. The forecast covers May 30 – June 5, 2025. [Refresh the data](#refresh-and-test) to analyze another period.

## What the data shows

Illegal parking accounted for **90,850 requests (17.4%)** citywide. The citywide ranking hides a different pattern in the Bronx and Manhattan, where residential noise was the most frequently reported problem.

| Borough | Total requests | Most reported problem | Reports | Share of borough requests |
| --- | ---: | --- | ---: | ---: |
| Brooklyn | 162,169 | Illegal parking | 37,651 | 23.2% |
| Queens | 129,667 | Illegal parking | 27,039 | 20.9% |
| Manhattan | 109,347 | Residential noise | 10,435 | 9.5% |
| Bronx | 98,299 | Residential noise | 14,933 | 15.2% |
| Staten Island | 20,870 | Illegal parking | 2,936 | 14.1% |

Another 419 requests had no specified borough and are included in the citywide total. Counts measure reporting activity. Several residents may report the same incident, and borough populations differ.

[Explore the ranking query](sql/analysis.sql) · [Inspect the underlying report](data/report.json)

## Model evaluation

Both models were tested on dates later than their training data. **Mean absolute error (MAE)** measures the average size of a prediction error in requests or hours. Lower is better.

| Prediction | Baseline MAE | Model MAE | Reduction in MAE |
| --- | ---: | ---: | ---: |
| Daily citywide demand | 828.9 requests | 502.0 requests | **39.4%** |
| Time to closure, capped at 7 days | 43.76 hours | 30.96 hours | **29.3%** |

### How many requests should teams expect?

For each day of the week, the forecast averages the four preceding occurrences of that weekday. During **May 23–29**, it outperformed repeating the previous week citywide and in four of five boroughs. **Staten Island was the exception**. Repeating the prior week produced an MAE of 55.9 requests, compared with 67.0 for the four-week average.

Using the full snapshot, the model projected **66,538 requests** for the following seven days. The included data ends before that forecast period, so its actual outcome is unknown here.

### How long might a request stay open?

A scikit-learn decision tree groups requests by borough and problem type. Each prediction uses the median capped closure time of the training records in its leaf. The model was evaluated on **68,265 requests created May 16–22**, with another week available to observe closures. The baseline predicts the overall training median for every case.

The target is capped at **168 hours**. Missing or invalid closure times receive the cap. A Closed status records an administrative action and cannot establish whether the underlying problem was fixed. With a mean error of about 31 hours, estimates are useful for comparing groups and too uncertain for individual service commitments.

Both evaluations cover a single week. Assessing year-round reliability would require repeated tests across seasons and holidays.

[Review the model code](analytics.py) · [Read the evaluation design](docs/data.md#closure-experiment)

## Architecture

```mermaid
flowchart TD
    A[NYC 311 API] --> B[Python collector]
    B --> C[Compressed CSV]
    C --> D[Validation and deduplication]
    D --> E[(SQLite or PostgreSQL)]
    E --> F[Daily SQL aggregates]
    E --> G[Closure model]
    F --> H[Demand forecast]
    G --> I[Snapshot report]
    H --> I
    I --> J[Offline dashboard]
    I --> K[FastAPI]
    E -->|PostgreSQL| L[dbt reporting view]
    L --> M[Power BI]
    N[Airflow schedule] -.-> B
```

| Layer | Implementation |
| --- | --- |
| [Collection](collect.py) | Requests one calendar day at a time, paginates responses, retries transient failures and rounds coordinates before writing a compressed CSV. |
| [Warehouse](warehouse.py) | Loads batches of 5,000 rows in a transaction and reconciles the stored count against accepted unique keys. |
| [SQL analytics](sql/schema.sql) | Links the request fact table to agency, problem and borough dimensions. The daily view preserves counts and duration sums for weighted reporting. |
| [Reporting](build.py) | Generates a compact JSON report and embeds the results in a standalone dashboard. [FastAPI](api.py) serves the same snapshot. |
| Optional integrations | [Airflow](dags/urbanpulse.py) schedules refreshes. [dbt](transform/) builds and tests a PostgreSQL reporting view. [Power Query and DAX](powerbi/) support Power BI Desktop. |

### Data quality

The pipeline accepted all 520,771 distinct request IDs. Records remain in total demand even when an individual field cannot support a particular calculation.

- **9,142** requests lacked usable coordinates and were omitted from the map.
- **138** invalid closure timestamps were cleared during validation.
- **511,709** requests had a Closed status and a valid interval for the descriptive closure metrics.

The geographic view groups coordinates rounded to 0.01°. The snapshot excludes street addresses and free-text descriptions. [Data dictionary and source checksum](docs/data.md)

## Reproduce the analysis

Use Python 3.12 and run commands from the extracted repository root. The default build uses SQLite and the included compressed CSV. No API key or notebook is required.

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe build.py
.\.venv\Scripts\python.exe -m uvicorn api:app --port 8000
```

**macOS or Linux**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python build.py
python -m uvicorn api:app --port 8000
```

Visit [the dashboard](http://127.0.0.1:8000) or [interactive API documentation](http://127.0.0.1:8000/docs). Stop the server with Ctrl+C. To serve the bundled report immediately, skip the build command.

| Endpoint | Output |
| --- | --- |
| [/health](http://127.0.0.1:8000/health) | Data cutoff and quality counters |
| [/summary?area=Brooklyn](http://127.0.0.1:8000/summary?area=Brooklyn) | Daily counts, leading problems, grid and forecast |
| [/areas](http://127.0.0.1:8000/areas) | Valid geographic filters |
| [/predict?area=Bronx&problem=Illegal%20Parking](http://127.0.0.1:8000/predict?area=Bronx&problem=Illegal%20Parking) | Estimated capped hours and sample size |
| [/estimates](http://127.0.0.1:8000/estimates) | Supported combinations and model evaluation |

## Refresh and test

The commands below assume an activated virtual environment. In PowerShell you can replace `python` with `.\.venv\Scripts\python.exe`.

```bash
# Download an inclusive range of at least 28 consecutive days
python collect.py 2025-04-04 2025-05-29
python build.py data/live.csv.gz

# Alternatively, fetch and build a recent 56-day window
python refresh.py

# Run the checks
python -m unittest discover -s tests -v
```

Each build **replaces** the working warehouse snapshot, report and dashboard. Use a dedicated database. The bundled source CSV stays intact. Run `python build.py` to restore the included period. Live records may change as agencies update cases. The README numbers refer to the shipped snapshot.

## PostgreSQL and Docker

Copy `.env.example` to `.env`, set a long random alphanumeric POSTGRES_PASSWORD, then run the following commands with Docker Compose. Allow the first build to finish loading the warehouse before starting dbt.

```bash
docker compose up --build -d db app
docker compose logs -f app
# Once Uvicorn is ready, press Ctrl+C to stop following logs
docker compose --profile analytics run --build --rm dbt
```

The dashboard uses port 8000. PostgreSQL uses port 5432. The optional dbt container builds and tests the reporting view. [Power BI setup, Airflow scheduling and Docker refresh instructions](docs/integrations.md).

## Testing and repository guide

The [test suite](tests/test_platform.py) checks duration calculations, invalid fields, repeatable imports, weekly forecast alignment and consistency between the report and API. The [GitHub Actions workflow](.github/workflows/ci.yml) runs builds against SQLite and PostgreSQL on pushes and pull requests.

The bundled results were generated with SQLite. See [verification scope](docs/integrations.md#verification-scope) for the integration checks that remain.

| Path | Purpose |
| --- | --- |
| [collect.py](collect.py) · [warehouse.py](warehouse.py) | Retry and paginate API requests, validate rows, batch inserts and reconcile counts |
| [sql/](sql/) · [transform/](transform/) | Schema, analytical queries, dbt model and tests |
| [analytics.py](analytics.py) · [build.py](build.py) | Backtests, geographic aggregation and report generation |
| [web/](web/) · [api.py](api.py) | Dashboard template and FastAPI routes |
| [dags/](dags/) · [powerbi/](powerbi/) | Optional Airflow DAG, Power Query and DAX measures |
| [tests/](tests/) · [.github/workflows/ci.yml](.github/workflows/ci.yml) | Unit tests and SQLite/PostgreSQL CI workflow |

## Data source and license

Source: [NYC Open Data · 311 Service Requests from 2020 to Present](https://data.cityofnewyork.us/d/erm2-nwe9), dataset `erm2-nwe9`. This independent analysis is unaffiliated with the City of New York. The [MIT license](LICENSE) covers the project code. City data remains subject to the [NYC Open Data terms](https://opendata.cityofnewyork.us/overview/terms-of-use/).
