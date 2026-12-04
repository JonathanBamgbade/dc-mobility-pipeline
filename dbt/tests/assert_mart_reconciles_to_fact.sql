-- Reconciliation: total departures in the mart must equal docked-start trips in the fact.
-- Fails (returns a row) if aggregation lost or double-counted trips.
with totals as (
    select
        (select coalesce(sum(departures), 0) from {{ ref('mart_station_daily') }}) as mart_departures,
        (select count(*) from {{ ref('fct_trips') }} where start_station_id is not null) as fact_departures
)
select *
from totals
where mart_departures <> fact_departures
