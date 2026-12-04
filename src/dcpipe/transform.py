from __future__ import annotations

import pandas as pd

REQUIRED_COLUMNS = [
    "ride_id",
    "rideable_type",
    "started_at",
    "ended_at",
    "start_station_name",
    "start_station_id",
    "end_station_name",
    "end_station_id",
    "start_lat",
    "start_lng",
    "end_lat",
    "end_lng",
    "member_casual",
]
TEXT_COLUMNS = [
    "ride_id",
    "rideable_type",
    "start_station_name",
    "start_station_id",
    "end_station_name",
    "end_station_id",
    "member_casual",
]
NUMERIC_COLUMNS = ["start_lat", "start_lng", "end_lat", "end_lng"]
TIMESTAMP_COLUMNS = ["started_at", "ended_at"]

LOAD_COLUMNS = REQUIRED_COLUMNS + ["source_month", "source_file"]


class SchemaError(ValueError):
    """The file does not have the expected columns (usually source schema drift)."""


class DataQualityError(ValueError):
    """The file parsed but is too broken to load."""


def validate_schema(df: pd.DataFrame) -> None:
    found = list(df.columns)
    present = set(found)
    missing = [c for c in REQUIRED_COLUMNS if c not in present]
    if missing:
        raise SchemaError(
            f"Missing expected columns: {missing}. Found columns: {found}"
        )


def standardize(df: pd.DataFrame, source_month: str, source_file: str) -> pd.DataFrame:
    validate_schema(df)
    out = df[REQUIRED_COLUMNS].copy()

    for col in TEXT_COLUMNS:
        out[col] = out[col].astype("string").str.strip()
        out[col] = out[col].mask(out[col] == "")
    out["member_casual"] = out["member_casual"].str.lower()

    for col in TIMESTAMP_COLUMNS:
        out[col] = pd.to_datetime(out[col], errors="coerce", format="mixed")
    for col in NUMERIC_COLUMNS:
        out[col] = pd.to_numeric(out[col], errors="coerce")

    out["source_month"] = pd.Timestamp(f"{source_month}-01").date()
    out["source_file"] = source_file
    return out[LOAD_COLUMNS]


def quality_report(df: pd.DataFrame) -> dict[str, int]:
    duration = df["ended_at"] - df["started_at"]
    return {
        "rows": int(len(df)),
        "null_ride_id": int(df["ride_id"].isna().sum()),
        "duplicate_ride_id": int(df["ride_id"].dropna().duplicated().sum()),
        "unparseable_timestamps": int(df["started_at"].isna().sum() + df["ended_at"].isna().sum()),
        "negative_duration": int((duration < pd.Timedelta(0)).sum()),
        "missing_start_station": int(df["start_station_id"].isna().sum()),
    }


def check_quality(df: pd.DataFrame, max_bad_timestamp_fraction: float = 0.01) -> dict[str, int]:
    if df.empty:
        raise DataQualityError("File contains no rows")
    report = quality_report(df)
    bad_fraction = report["unparseable_timestamps"] / (2 * report["rows"])
    if bad_fraction > max_bad_timestamp_fraction:
        raise DataQualityError(
            f"{bad_fraction:.1%} of timestamps could not be parsed "
            f"(limit {max_bad_timestamp_fraction:.1%}); refusing to load."
        )
    return report
