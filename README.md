<div align="center">

<img src="docs/overview.svg" alt="UrbanPulse daily NYC 311 request volume from April 4 to May 29, 2025" width="100%">

<h1>UrbanPulse</h1>

<strong>Smart City Data Engineering &amp; Predictive Analytics</strong>

<p>From NYC 311 service requests to borough-level demand forecasts and time-to-closure estimates.</p>

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-DF7510?logo=scikitlearn&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-00796B?logo=fastapi&logoColor=white)
[![License](https://img.shields.io/badge/License-MIT-172E49)](LICENSE)

[Overview](#overview) · [Dashboard](#interactive-dashboard) · [Findings](#borough-insights) · [Architecture](#system-architecture) · [Results](#model-evaluation) · [Setup](#installation) · [Testing](#testing-and-continuous-integration)

</div>

---

## Overview

Which service requests account for the most work in each borough? Can a simple weekday forecast improve on last week's numbers? UrbanPulse answers both questions using a reproducible snapshot of [NYC Open Data](https://data.cityofnewyork.us/d/erm2-nwe9).

| Service requests | Calendar days | Agencies | Problem types | Geographic coverage |
| ---: | ---: | ---: | ---: | --- |
| **520,771** | 56 | 14 | 177 | All five NYC boroughs |

The four-week weekday average reduced citywide forecast error by **39.4%** in the test week. A borough-level check revealed an exception. In Staten Island, repeating the previous week was more accurate. The dashboard lets readers explore where the citywide result holds and where it breaks down.

## Interactive dashboard

**Download the repository ZIP, extract it and open `dashboard.html` in your browser.** On Windows, double-clicking `start.bat` opens the same dashboard. The report runs offline without installing Python or connecting to a database.

| Question | How to explore it |
| --- | --- |
| Which problems drive local demand? | Switch from **Citywide** to **Bronx** and compare the ranked bars. |
| Where are requests concentrated? | Hover over the coordinate grid to inspect counts in each cell. |
| How long might a case remain open? | Select a borough and problem under **Time to closure** and check the training sample size. |
| What workload does the forecast imply? | Compare the solid and dashed lines, then select **Export daily CSV** to examine the values. |

> [!NOTE]
> The bundled data covers **April 4 – May 29, 2025**. The forecast of **66,538 requests** covers May 30 – June 5, 2025. Actual counts for those seven days fall outside the snapshot. [Refresh the data](#refresh-and-test) to analyze a different period.

## Borough insights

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

---

## System architecture

```mermaid
flowchart TD
    A[NYC 311 API] --> B[Python collector]
    B --> C[Compressed CSV]
    C --> D[Validation and deduplication]
    D --> E[(SQLite or PostgreSQL)]
    E --> F[Daily SQL aggregates]
    E --> G[Closure model]
    F --> H[Demand forecast]
    G --> I[JSON report]
    H --> I
    I --> J[Offline dashboard]
    I --> K[FastAPI]
    E -->|PostgreSQL| L[dbt reporting view]
    L --> M[Power BI]
    N[Airflow schedule] -.-> B
```

The included build uses SQLite. PostgreSQL supports the same request schema and adds a reporting path through dbt and Power BI. The dashboard embeds the report at build time, so filtering by borough requires no database queries.

| Layer | Implementation |
| --- | --- |
| [Collection](collect.py) | Requests one calendar day at a time, paginates responses, retries transient failures and rounds coordinates before writing a compressed CSV. |
| [Warehouse](warehouse.py) | Loads batches of 5,000 rows in a transaction and reconciles the stored count against accepted unique keys. |
| [SQL analytics](sql/schema.sql) | Links the request fact table to agency, problem and borough dimensions. The daily view preserves counts and duration sums for weighted reporting. |
| [Reporting](build.py) | Generates a compact JSON report and embeds the results in a standalone dashboard. [FastAPI](api.py) serves the same snapshot. |
| Optional integrations | [Airflow](dags/urbanpulse.py) schedules refreshes. [dbt](transform/) builds and tests a PostgreSQL reporting view. [Power Query and DAX](powerbi/) support Power BI Desktop. |

## Data quality and relational design

Each row in `request` represents one service request. Its primary key comes from the city's `unique_key` field. Foreign keys connect it to the `agency`, `problem` and `borough` tables. The `daily_volume` view stores counts and duration sums so analysts can calculate a weighted mean across groups.

The pipeline accepted all 520,771 distinct request IDs. Records remain in total demand even when an individual field cannot support a particular calculation.

- **9,142** requests lacked usable coordinates and were omitted from the map.
- **138** invalid closure timestamps were cleared during validation.
- **511,709** requests had a Closed status and a valid interval for the descriptive closure metrics.

The geographic view groups coordinates rounded to 0.01°. The snapshot excludes street addresses and free-text descriptions. [Data dictionary and source checksum](docs/data.md)

---

## Model evaluation

Each evaluation uses a later week of data than the training period. **Mean absolute error (MAE)** measures the average size of the error in the original units. Lower values indicate more accurate predictions.

$$
\mathrm{MAE}=\frac{1}{n}\sum_{i=1}^{n}\left|y_i-\hat{y}_i\right|
$$

| Task | Baseline | Model | Baseline MAE | Model MAE | Error reduction |
| --- | --- | --- | ---: | ---: | ---: |
| Daily demand | Repeat prior week | Four-week weekday mean | 828.9 requests | 502.0 requests | **39.4%** |
| Capped closure time | Training median | Decision tree with leaf medians | 43.76 hours | 30.96 hours | **29.3%** |

### Demand forecast by borough

For each day from May 23 through May 29, the model averaged the four preceding observations of the same weekday from the training period. The table shows mean absolute error in requests per day.

| Borough | Repeat prior week | Weekday mean | Lower error |
| --- | ---: | ---: | --- |
| Brooklyn | 232.4 | 180.7 | Weekday mean |
| Queens | 292.3 | 137.1 | Weekday mean |
| Manhattan | 237.0 | 129.3 | Weekday mean |
| Bronx | 147.0 | 85.0 | Weekday mean |
| Staten Island | 55.9 | 67.0 | Repeat prior week |

### Time to closure

The decision tree uses borough and problem type. Each leaf predicts the median capped closure time among its training records. The dashboard displays combinations with at least 30 training examples.

| Phase | Dates in 2025 | Purpose |
| --- | --- | --- |
| Training | April 4 – May 8 | Fit the tree and calculate the baseline median. |
| Follow-up | May 9–15 | Allow seven days for the last training cases to close. |
| Evaluation | May 16–22 | Score predictions for 68,265 new requests. |
| Follow-up | May 23–29 | Observe the final evaluation cases for seven days. |

### Limitations

The target is capped at **168 hours**. Missing or invalid closure times receive the cap. A Closed status records an administrative action and cannot establish whether the underlying problem was fixed. With a mean error of about 31 hours, estimates are useful for comparing groups and too uncertain for individual service commitments.

Both evaluations cover a single week. Assessing year-round reliability would require repeated tests across seasons and holidays.

[Review the model code](analytics.py) · [Read the evaluation design](docs/data.md#closure-experiment)

---

## Installation

Use Python 3.12 from the repository root to rebuild the snapshot or run the API. The offline dashboard works independently of these steps.

<details>
<summary><strong>Windows PowerShell</strong></summary>

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe build.py
.\.venv\Scripts\python.exe -m uvicorn api:app --port 8000
```

</details>

<details>
<summary><strong>macOS or Linux</strong></summary>

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python build.py
python -m uvicorn api:app --port 8000
```

</details>

<details>
<summary><strong>Docker Compose, PostgreSQL and dbt</strong></summary>

Copy `.env.example` to `.env`, set a long random alphanumeric POSTGRES_PASSWORD, then run the following commands with Docker Compose. Allow the first build to finish loading the warehouse before starting dbt.

```bash
docker compose up --build -d db app
docker compose logs -f app
# Once Uvicorn is ready, press Ctrl+C to stop following logs
docker compose --profile analytics run --build --rm dbt
```

The dashboard uses port 8000. PostgreSQL uses port 5432. The optional dbt container builds and tests the reporting view. [Power BI setup, Airflow scheduling and Docker refresh instructions](docs/integrations.md).

</details>

## API reference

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

## Testing and continuous integration

The [test suite](tests/test_platform.py) checks duration calculations, invalid fields, repeatable imports, weekly forecast alignment and consistency between the report and API. The [GitHub Actions workflow](.github/workflows/ci.yml) runs builds against SQLite and PostgreSQL on pushes and pull requests.

The bundled results were generated with SQLite. See [verification scope](docs/integrations.md#verification-scope) for the integration checks that remain.

## Repository guide

| Path | Purpose |
| --- | --- |
| [collect.py](collect.py) · [warehouse.py](warehouse.py) | Retry and paginate API requests, validate rows, batch inserts and reconcile counts |
| [sql/](sql/) · [transform/](transform/) | Schema, analytical queries, dbt model and tests |
| [analytics.py](analytics.py) · [build.py](build.py) | Backtests, geographic aggregation and report generation |
| [web/](web/) · [api.py](api.py) | Dashboard template and FastAPI routes |
| [dags/](dags/) · [powerbi/](powerbi/) | Optional Airflow DAG, Power Query and DAX measures |
| [tests/](tests/) · [.github/workflows/ci.yml](.github/workflows/ci.yml) | Unit tests and SQLite/PostgreSQL CI workflow |

## Future development

- Evaluate forecasts across multiple seasons using rolling weekly test periods.
- Compare weekday averages with holiday-aware forecasts for each borough.
- Measure closure errors separately by agency and problem type to identify groups with unreliable estimates.

## Data source and license

The [NYC 311 Service Requests dataset](https://data.cityofnewyork.us/d/erm2-nwe9) is published by NYC Open Data under dataset ID `erm2-nwe9`. The [MIT license](LICENSE) covers the project code. The [NYC Open Data terms](https://opendata.cityofnewyork.us/overview/terms-of-use/) apply to the city data.

UrbanPulse is an independent project unaffiliated with the City of New York.

---

<div align="center">

[Back to overview](#overview) · [Data dictionary](docs/data.md) · [Integration guide](docs/integrations.md)

</div>
