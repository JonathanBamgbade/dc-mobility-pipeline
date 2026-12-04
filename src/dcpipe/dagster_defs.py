import os
from pathlib import Path

from dagster import (
    AssetExecutionContext,
    AssetKey,
    AssetSelection,
    Definitions,
    MaterializeResult,
    MetadataValue,
    MonthlyPartitionsDefinition,
    ScheduleDefinition,
    asset,
    build_schedule_from_partitioned_job,
    define_asset_job,
)
from dagster_dbt import DbtCliResource, DbtProject, dbt_assets

from dcpipe.pipeline import run_month

from dagster import Definitions

DBT_DIR = Path(__file__).resolve().parents[2] / "dbt"
os.environ.setdefault("DBT_PROFILES_DIR", str(DBT_DIR))

monthly = MonthlyPartitionsDefinition(start_date="2021-01-01")

@asset(
    key=AssetKey(["raw", "bikeshare_trips"]),
    partitions_def=monthly,
    group_name="raw",
    compute_kind="python",
    description="One month of Capital Bikeshare trips, loaded idempotently into Postgres.",
)
def bikeshare_raw_trips(context: AssetExecutionContext) -> MaterializeResult:
    month = context.partition_key[:7]  # '2024-03-01' -> '2024-03'
    result = run_month(month)
    return MaterializeResult(
        metadata={
            "rows": MetadataValue.int(result.rows),
            **{k: MetadataValue.int(v) for k, v in result.report.items()},
        }
    )


dbt_project = DbtProject(project_dir=DBT_DIR)
dbt_project.prepare_if_dev()


@dbt_assets(manifest=dbt_project.manifest_path)
def dc_dbt_models(context: AssetExecutionContext, dbt: DbtCliResource):
    yield from dbt.cli(["build"], context=context).stream()


raw_job = define_asset_job(
    "bikeshare_raw_job",
    selection=AssetSelection.assets(bikeshare_raw_trips),
    partitions_def=monthly,
)
dbt_job = define_asset_job("dbt_build_job", selection=AssetSelection.assets(dc_dbt_models))

raw_schedule = build_schedule_from_partitioned_job(raw_job, hour_of_day=6, day_of_month=5)
dbt_schedule = ScheduleDefinition(job=dbt_job, cron_schedule="0 12 5 * *")

defs = Definitions(
    assets=[bikeshare_raw_trips, dc_dbt_models],
    jobs=[raw_job, dbt_job],
    schedules=[raw_schedule, dbt_schedule],
    resources={"dbt": DbtCliResource(project_dir=dbt_project)},
)