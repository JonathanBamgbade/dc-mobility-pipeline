from __future__ import annotations

import argparse
import logging
from dataclasses import dataclass
from pathlib import Path

from dcpipe.config import Settings, get_settings
from dcpipe.load import connect, ensure_schema, load_month
from dcpipe.sources.bikeshare import (
    download_month,
    month_to_filename,
    months_between,
    read_trips_csv,
    read_trips_zip,
)
from dcpipe.transform import check_quality, standardize

log = logging.getLogger("dcpipe")


@dataclass
class RunResult:
    month: str
    rows: int
    report: dict[str, int]


def run_month(
    month: str, csv_path: Path | None = None, settings: Settings | None = None
) -> RunResult:
    settings = settings or get_settings()

    if csv_path is not None:
        raw = read_trips_csv(csv_path)
        source_file = csv_path.name
    else:
        zip_path = download_month(month, settings.data_dir, settings.bikeshare_base_url)
        raw = read_trips_zip(zip_path)
        source_file = month_to_filename(month)

    trips = standardize(raw, source_month=month, source_file=source_file)
    report = check_quality(trips)
    log.info("%s quality report: %s", month, report)

    with connect(settings.dsn) as conn:
        ensure_schema(conn)
        rows = load_month(conn, trips, month)
    log.info("%s loaded %d rows into raw", month, rows)
    return RunResult(month=month, rows=rows, report=report)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Load Capital Bikeshare trips into Postgres.")
    parser.add_argument("--month", required=True, help="YYYY-MM (start month for a range)")
    parser.add_argument("--end-month", help="YYYY-MM; load every month from --month to here")
    parser.add_argument("--csv", type=Path, help="Load a local CSV instead of downloading")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if args.csv and args.end_month:
        parser.error("--csv loads a single month; drop --end-month")

    months = months_between(args.month, args.end_month) if args.end_month else [args.month]
    for month in months:
        run_month(month, csv_path=args.csv)


if __name__ == "__main__":
    main()
