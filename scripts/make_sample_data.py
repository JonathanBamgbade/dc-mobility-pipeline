from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data" / "sample" / "sample_trips.csv"

STATIONS = [
    ("31001", "Lincoln Memorial", 38.8893, -77.0502),
    ("31002", "Union Station", 38.8973, -77.0063),
    ("31003", "Dupont Circle", 38.9096, -77.0434),
    ("31004", "Eastern Market", 38.8845, -76.9953),
    ("31005", "Georgetown Waterfront", 38.9023, -77.0617),
    ("31006", "Navy Yard", 38.8765, -77.0003),
    ("31007", "Columbia Heights", 38.9285, -77.0328),
    ("31008", "U Street", 38.9170, -77.0289),
]
COLUMNS = [
    "ride_id", "rideable_type", "started_at", "ended_at",
    "start_station_name", "start_station_id", "end_station_name", "end_station_id",
    "start_lat", "start_lng", "end_lat", "end_lng", "member_casual",
]  # fmt: skip


def make_rows(n: int = 240, seed: int = 7) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    for _i in range(n):
        start = datetime(2024, 3, 1) + timedelta(
            days=rng.randrange(31), hours=rng.randrange(6, 22), minutes=rng.randrange(60),
            seconds=rng.randrange(60),
        )  # fmt: skip
        duration = timedelta(seconds=rng.randrange(120, 3000))
        s, e = rng.choice(STATIONS), rng.choice(STATIONS)
        electric = rng.random() < 0.3
        row = {
            "ride_id": f"{rng.getrandbits(64):016X}",
            "rideable_type": "electric_bike" if electric else "classic_bike",
            "started_at": start.strftime("%Y-%m-%d %H:%M:%S"),
            "ended_at": (start + duration).strftime("%Y-%m-%d %H:%M:%S"),
            "start_station_name": s[1], "start_station_id": s[0],
            "end_station_name": e[1], "end_station_id": e[0],
            "start_lat": s[2], "start_lng": s[3], "end_lat": e[2], "end_lng": e[3],
            "member_casual": rng.choice(["member", "member", "casual"]),
        }  # fmt: skip
        if electric and rng.random() < 0.5:  # dockless e-bike: no station
            row.update(
                start_station_name="",
                start_station_id="",
                end_station_name="",
                end_station_id="",
            )
        rows.append(row)

    # --- deliberate problems ---
    rows += [dict(r) for r in rows[:3]]  # 3 exact duplicates
    for r in rows[10:13]:  # 3 negative durations (end before start)
        r["started_at"], r["ended_at"] = r["ended_at"], r["started_at"]
    rows[20]["ride_id"] = ""  # 2 missing ride_ids
    rows[21]["ride_id"] = ""
    short_end = datetime.fromisoformat(rows[30]["started_at"]) + timedelta(seconds=25)
    rows[30]["ended_at"] = short_end.strftime("%Y-%m-%d %H:%M:%S")  # short trip
    rows[40]["member_casual"] = "Member"  # mixed case
    rows[41]["member_casual"] = "CASUAL"
    rows[50]["started_at"] = rows[50]["started_at"].replace(" ", "T")  # mixed timestamp format
    return rows


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    rows = make_rows()
    with OUT.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
