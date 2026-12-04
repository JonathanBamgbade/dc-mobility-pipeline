with departures as (

    select
        start_station_id                  as station_id,
        start_date                        as date_day,
        count(*)                          as departures,
        avg(duration_seconds)::int        as avg_trip_seconds
    from {{ ref('fct_trips') }}
    where start_station_id is not null
    group by 1, 2

),

arrivals as (

    select
        end_station_id                    as station_id,
        ended_at::date                    as date_day,
        count(*)                          as arrivals
    from {{ ref('fct_trips') }}
    where end_station_id is not null
    group by 1, 2

),

combined as (

    select
        coalesce(d.station_id, a.station_id)  as station_id,
        coalesce(d.date_day, a.date_day)      as date_day,
        coalesce(d.departures, 0)             as departures,
        coalesce(a.arrivals, 0)               as arrivals,
        d.avg_trip_seconds
    from departures d
    full outer join arrivals a
        on d.station_id = a.station_id
       and d.date_day = a.date_day

)

select
    c.station_id || '|' || c.date_day::text   as station_day_key,
    c.station_id,
    s.station_name,
    s.lat,
    s.lng,
    c.date_day,
    c.departures,
    c.arrivals,
    c.departures - c.arrivals                 as net_flow,
    c.avg_trip_seconds
from combined c
left join {{ ref('dim_stations') }} s using (station_id)

