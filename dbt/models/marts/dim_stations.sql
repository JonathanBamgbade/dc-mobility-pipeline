with observations as (

    select
        start_station_id   as station_id,
        start_station_name as station_name,
        start_lat          as lat,
        start_lng          as lng,
        started_at         as seen_at
    from {{ ref('stg_bikeshare__trips') }}
    where start_station_id is not null

    union all

    select
        end_station_id,
        end_station_name,
        end_lat,
        end_lng,
        ended_at
    from {{ ref('stg_bikeshare__trips') }}
    where end_station_id is not null

),

ranked as (

    select
        *,
        row_number() over (partition by station_id order by seen_at desc) as _row_num
    from observations

)

select
    station_id,
    station_name,
    lat,
    lng
from ranked
where _row_num = 1
