from pathlib import Path

import pandas as pd
import pytest

from dcpipe.sources.bikeshare import read_trips_csv
from dcpipe.transform import (
    LOAD_COLUMNS,
    DataQualityError,
    SchemaError,
    check_quality,
    quality_report,
    standardize,
)

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "sample" / "sample_trips.csv"


@pytest.fixture(scope="module")
def sample() -> pd.DataFrame:
    return standardize(read_trips_csv(SAMPLE), "2024-03", SAMPLE.name)


def test_standardize_returns_exact_load_columns(sample):
    assert list(sample.columns) == LOAD_COLUMNS


def test_standardize_keeps_every_row(sample):
    assert len(sample) == len(read_trips_csv(SAMPLE))


def test_member_type_is_lowercased(sample):
    assert set(sample["member_casual"].dropna()) <= {"member", "casual"}


def test_blank_strings_become_nulls(sample):
    assert sample["ride_id"].isna().sum() == 2
    assert sample["start_station_id"].isna().sum() > 0


def test_mixed_timestamp_formats_all_parse(sample):
    assert sample["started_at"].notna().all()
    assert sample["ended_at"].notna().all()


def test_source_metadata_added(sample):
    assert (sample["source_month"].astype(str) == "2024-03-01").all()
    assert (sample["source_file"] == SAMPLE.name).all()


def test_missing_columns_raise_schema_error():
    with pytest.raises(SchemaError, match="Missing expected columns"):
        standardize(pd.DataFrame({"ride_id": ["A"]}), "2024-03", "x.csv")


def test_quality_report_counts_known_problems(sample):
    report = quality_report(sample)
    assert report["null_ride_id"] == 2
    assert report["duplicate_ride_id"] == 3
    assert report["negative_duration"] == 3
    assert report["unparseable_timestamps"] == 0


def test_check_quality_passes_on_sample(sample):
    assert check_quality(sample)["rows"] == len(sample)


def test_check_quality_rejects_empty():
    empty = standardize(read_trips_csv(SAMPLE).iloc[0:0], "2024-03", "x.csv")
    with pytest.raises(DataQualityError, match="no rows"):
        check_quality(empty)


def test_check_quality_rejects_mostly_unparseable_timestamps():
    raw = read_trips_csv(SAMPLE)
    raw["started_at"] = "not a date"
    broken = standardize(raw, "2024-03", "x.csv")
    with pytest.raises(DataQualityError, match="could not be parsed"):
        check_quality(broken)
