# DC Mobility Pipeline

![CI](https://github.com/JonathanBamgbade/dc-mobility-pipeline/actions/workflows/ci.yml/badge.svg)

A pipeline that turns raw Capital Bikeshare trip files into tested, analysis-ready
tables so an operations planner can see which stations gain or lose bikes.

## Architecture

```mermaid
flowchart LR
    A[Capital Bikeshare<br/>monthly files] --> B[Python loader<br/>validate and load]
    B --> C[(Postgres<br/>raw.bikeshare_trips)]
    C --> D[dbt staging<br/>dedupe and validate]
    D --> E[dbt marts<br/>fct_trips, dim_stations,<br/>dim_date, mart_station_daily]
    E -.-> G[Dashboard<br/>planned]
    F[Dagster<br/>schedules and lineage] -.-> B
    F -.-> D
```

![Dagster lineage](docs/lineage.png)

## Tech stack

| Tool | What it does here |
| --- | --- |
| Python (pandas, requests, psycopg) | Downloads a month of trips, validates the file, and loads it into the database |
| Postgres | Hosts the raw, staging, and mart tables |
| dbt | Removes bad rows and builds tested, documented tables from the raw data |
| Dagster | Runs the load and the dbt models every month, supports backfills, and draws the lineage graph |
| Docker | Runs Postgres the same way on any machine |
| pytest, ruff, GitHub Actions | Unit tests, linting, and automatic checks on every push |

## Quickstart

Requires Python 3.12, Docker Desktop, and `make`.

```bash
git clone https://github.com/YOUR-USERNAME/dc-mobility-pipeline.git
cd dc-mobility-pipeline
python3.12 -m venv .venv
source .venv/bin/activate
make install
docker compose up -d postgres
make load-sample        # loads the synthetic sample file into raw.bikeshare_trips
make dbt-build          # builds the models and runs all dbt tests
make test               # runs the Python unit tests
dagster dev -m dcpipe.dagster_defs     # UI at http://localhost:3000
```

The default settings work out of the box. To override them (database host, password,
data location), set the environment variables listed in `.env.example`. Docker Compose
reads a `.env` file automatically; the Python code reads variables from your shell.

On the sample data you should see 243 raw rows, 235 clean trips in staging, 8 stations,
and 31 days.

To load real data instead of the sample (set `BIKESHARE_BASE_URL` first if the file host
has changed):

```bash
python -m dcpipe.pipeline --month 2024-03
python -m dcpipe.pipeline --month 2024-01 --end-month 2024-06     # backfill a range
```

## Data model

| Layer | Model | One row per | Purpose |
| --- | --- | --- | --- |
| Raw | `raw.bikeshare_trips` | trip, as published | Landing table, loaded faithfully with load metadata |
| Staging | `stg_bikeshare__trips` | ride_id | Deduplicated, validated trips; short trips are flagged |
| Fact | `fct_trips` | trip | Incremental table of every valid trip |
| Dimension | `dim_stations` | station | Latest known name and coordinates |
| Dimension | `dim_date` | calendar day | Date attributes such as weekday and weekend |
| Mart | `mart_station_daily` | station per day | Departures, arrivals, and net flow, with coordinates for maps |

## Design decisions

- **Idempotent loads.** Each month is deleted and re-inserted in one transaction, so
  re-running a month never creates duplicates, and a failed load leaves the old data intact.
- **ELT, not ETL.** Python loads the raw data as published and dbt does all the filtering,
  so every rule is visible, documented, and tested in SQL.
- **Incremental fact table.** `fct_trips` only processes rows loaded since its last run and
  replaces trips by `ride_id`, so reloading a month does not rebuild all of history.
- **Reconciliation test.** A test checks that total departures in the mart equal the trips
  in the fact table, so the pipeline fails loudly if aggregation loses or double-counts trips.
- **Flag, don't delete, short trips.** Trips under 60 seconds stay in the data with
  `is_short_trip = true`, so analysts decide what to do with them and nothing is lost silently.
- **Fail fast on bad files.** A file with missing columns or mostly unparseable timestamps
  is rejected instead of half-loaded.

## Testing and CI

- **pytest** covers month parsing, file names and URLs, reading zip files, standardizing
  messy data (duplicates, missing IDs, mixed timestamp formats), and the file quality checks.
- **dbt tests** cover uniqueness, not-null columns, accepted values, relationships between
  tables, negative durations, and the mart reconciliation described above.
- **GitHub Actions** runs on every push: lint with ruff, unit tests, load the sample data
  into a Postgres service, and run `dbt build`.

## Known limitations and next steps

- If a reloaded month no longer contains a ride that an earlier load had, `fct_trips` keeps
  the stale ride.
- Only the file format from December 2020 onward is supported.
- Timestamps are local wall-clock time with no timezone, so daylight saving edge cases exist.
- Downloads depend on the Capital Bikeshare file location, which is configurable with
  `BIKESHARE_BASE_URL`.
- `dagster dev` runs the UI and scheduler in one process; a production deployment would split them.
- Next: a dashboard (FastAPI plus a React and Leaflet map of net flow by station), then a
  natural-language question assistant with an evaluation set.
