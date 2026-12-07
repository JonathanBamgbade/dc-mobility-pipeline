import io
import zipfile

import pytest

from dcpipe.sources.bikeshare import (
    month_to_filename,
    month_url,
    months_between,
    parse_month,
    read_trips_zip,
)


def test_parse_month_accepts_valid():
    assert parse_month("2024-03") == (2024, 3)


@pytest.mark.parametrize("bad", ["2024-3", "202403", "2024-13", "2024-00", "March 2024", ""])
def test_parse_month_rejects_invalid(bad):
    with pytest.raises(ValueError):
        parse_month(bad)


def test_filename_and_url():
    assert month_to_filename("2024-03") == "202403-capitalbikeshare-tripdata.zip"
    assert (
        month_url("2024-03", "https://example.com/data/")
        == "https://example.com/data/202403-capitalbikeshare-tripdata.zip"
    )


def test_months_between_crosses_year_boundary():
    assert months_between("2023-11", "2024-02") == ["2023-11", "2023-12", "2024-01", "2024-02"]


def test_months_between_single_month():
    assert months_between("2024-03", "2024-03") == ["2024-03"]


def test_months_between_rejects_reversed_range():
    with pytest.raises(ValueError):
        months_between("2024-05", "2024-03")


def test_read_trips_zip_ignores_macos_metadata(tmp_path):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("__MACOSX/._trips.csv", "junk")
        csv_text = "ride_id,member_casual\nA1,member\n"
        archive.writestr("202403-capitalbikeshare-tripdata.csv", csv_text)
    path = tmp_path / "202403-capitalbikeshare-tripdata.zip"
    path.write_bytes(buffer.getvalue())

    df = read_trips_zip(path)

    assert list(df.columns) == ["ride_id", "member_casual"]
    assert df.loc[0, "ride_id"] == "A1"
