from __future__ import annotations

from pathlib import Path

import pandas as pd
import psycopg

from dcpipe.transform import LOAD_COLUMNS

DDL_PATH = Path(__file__).resolve().parents[2] / "sql" / "raw_ddl.sql"
RAW_TABLE = "raw.bikeshare_trips"


def connect(dsn: str) -> psycopg.Connection:
    return psycopg.connect(dsn)


def ensure_schema(conn: psycopg.Connection) -> None:
    with conn.transaction():
        conn.execute(DDL_PATH.read_text())

def _rows(df: pd.DataFrame):
    clean = df.astype(object).where(df.notna(), None)
    return clean.itertuples(index=False, name=None)

def load_month(conn: psycopg.Connection, df: pd.DataFrame, source_month: str) -> int:
    month_start = f"{source_month}-01"
    columns = ", ".join(LOAD_COLUMNS)
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(f"delete from {RAW_TABLE} where source_month = %s", (month_start,))
            with cur.copy(f"copy {RAW_TABLE} ({columns}) from stdin") as copy:
                for row in _rows(df):
                    copy.write_row(row)
    return len(df)
