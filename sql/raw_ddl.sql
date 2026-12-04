CREATE schema IF NOT EXISTS raw;

CREATE TABLE IF NOT EXISTS raw.bikeshare_trips (
    ride_id             text,
    rideable_type       text,
    started_at          timestamp,
    ended_at            timestamp,
    start_station_name  text,
    start_station_id    text,
    end_station_name    text,
    end_station_id      text,
    start_lat           double precision,
    start_lng           double precision,
    end_lat             double precision,
    end_lng             double precision,
    member_casual       text,
    source_month        date        not null,
    source_file         text        not null,
    _loaded_at          timestamptz not null default now()
);

CREATE index IF NOT EXISTS bikeshare_trips_source_month_idx
    on raw.bikeshare_trips (source_month)

