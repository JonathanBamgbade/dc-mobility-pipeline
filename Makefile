.PHONY: install up down sample load-sample dbt-build dbt-docs test lint psql

export DBT_PROFILES_DIR := dbt

install:
	pip install -r requirements.txt && pip install -e .

up:            ## start Postgres + Dagster UI (http://localhost:3000)
	docker compose up --build -d

down:
	docker compose down

sample:        ## regenerate the synthetic sample file
	python scripts/make_sample_data.py

load-sample:   ## load the sample file into raw (needs Postgres running)
	python -m dcpipe.pipeline --month 2024-03 --csv data/sample/sample_trips.csv

dbt-build:     ## run all dbt models and tests
	dbt build --project-dir dbt

dbt-docs:      ## generate and serve the dbt docs site with lineage graph
	dbt docs generate --project-dir dbt && dbt docs serve --project-dir dbt

test:
	pytest -q

lint:
	ruff check .

psql:
	psql "postgresql://$${POSTGRES_USER:-dcpipe}:$${POSTGRES_PASSWORD:-dcpipe}@$${POSTGRES_HOST:-localhost}:$${POSTGRES_PORT:-5432}/$${POSTGRES_DB:-warehouse}"
