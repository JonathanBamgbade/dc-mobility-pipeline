with source as (

    select * from {{ source('raw', 'bikeshare_trips') }}
    where ride_id is not null

),

deduplicated as (

    select
        *,
        row_number() over (partition by ride_id order by _loaded_at desc) as _row_num
    from source

)

select
    ride_id,
    rideable_type,
    member_casual                                        as member_type,
    started_at,
    ended_at,
    extract(epoch from (ended_at - started_at))::int     as duration_seconds,
    extract(epoch from (ended_at - started_at)) < 60     as is_short_trip,
    start_station_id,
    start_station_name,
    end_station_id,
    end_station_name,
    start_lat,
    start_lng,
    end_lat,
    end_lng,
    source_month,
    _loaded_at

from deduplicated
where _row_num = 1
  and started_at is not null
  and ended_at is not null
  and ended_at >= started_at