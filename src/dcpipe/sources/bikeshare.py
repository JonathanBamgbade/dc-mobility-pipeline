from __future__ import annotations

import re
import zipfile
from pathlib import Path

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

_PATTERN = re.compile(r"(\d{4})-(0[1-9]|1[0-2])")

class DownloadError(RuntimeError):
    """Raised when a monthly file is missing or unreadable."""


def parse_month(month: str) -> tuple[int, int]:
    match = _PATTERN.fullmatch(month) if isinstance(month, str) else None
    if match is None:
        raise ValueError(f"Invalid year-month (expected YYYY-MM): {month!r}")
    return int(match.group(1)), int(match.group(2))


def month_to_filename(month: str) -> str:
    try:
        parsed_month = parse_month(month)
    except ValueError as err:
        raise ValueError(f"Invalid year-month (expected YYYY-MM): {month!r}") from err
    month_str = parsed_month[1]
    if month_str < 10:
        month_str = '0' + str(month_str)
    return str(parsed_month[0]) + str(month_str) + '-capitalbikeshare-tripdata.zip'

def month_url(month: str, base_url: str) -> str:
    return f"{base_url.rstrip('/')}/{month_to_filename(month)}"


def months_between(start: str, end: str) -> list[str]:
    start_year, start_month = parse_month(start)
    end_year, end_month = parse_month(end)
    first = start_year * 12 + start_month - 1
    last = end_year * 12 + end_month - 1
    if first > last:
        raise ValueError(f"start {start!r} is after end {end!r}")
    return [f"{i // 12:04d}-{i % 12 + 1:02d}" for i in range(first, last + 1)]
    
def _session() -> requests.Session:
    session = requests.Session()
    retry = Retry(total=4, backoff_factor=1.5, status_forcelist=(500, 502, 503, 504))
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session

def download_month(
    month: str,
    dest_dir: Path,
    base_url: str,
    session: requests.Session | None = None,
    timeout: int = 60,
) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / month_to_filename(month)
    if dest.exists() and dest.stat().st_size > 0:
        return dest

    url = month_url(month, base_url)
    session = session or _session()
    response = session.get(url, stream=True, timeout=timeout)
    if response.status_code == 404:
        raise DownloadError(f"No file published for {month} at {url}")
    response.raise_for_status()

    partial = dest.with_suffix(dest.suffix + ".part")
    with partial.open("wb") as handle:
        for chunk in response.iter_content(chunk_size=1 << 20):
            handle.write(chunk)
    partial.replace(dest)
    return dest


def read_trips_zip(path: Path) -> pd.DataFrame:
    with zipfile.ZipFile(path) as archive:
        csv_names = [
            name
            for name in archive.namelist()
            if name.lower().endswith(".csv") and not name.startswith("__MACOSX")
        ]
        if not csv_names:
            raise DownloadError(f"No CSV found inside {path}")
        with archive.open(csv_names[0]) as handle:
            return pd.read_csv(handle, dtype=str)


def read_trips_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str)
