{{
    config(
        materialized='incremental',
        unique_key='ride_id',
        incremental_strategy='delete+insert',
        on_schema_change='append_new_columns'
    )
}}

select
    ride_id,
    rideable_type,
    member_type,
    started_at,
    ended_at,
    started_at::date as start_date,
    duration_seconds,
    is_short_trip,
    start_station_id,
    end_station_id,
    start_lat,
    start_lng,
    end_lat,
    end_lng,
    source_month,
    _loaded_at

from {{ ref('stg_bikeshare__trips') }}

{% if is_incremental() %}
where _loaded_at > (select coalesce(max(_loaded_at), '1900-01-01'::timestamptz) from {{ this }})
{% endif %}
