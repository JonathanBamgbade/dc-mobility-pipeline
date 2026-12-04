with bounds as (

    select
        min(start_date) as first_day,
        max(start_date) as last_day
    from {{ ref('fct_trips') }}

)

select
    d::date                                       as date_day,
    extract(year from d)::int                     as year,
    extract(month from d)::int                    as month,
    to_char(d, 'Mon')                             as month_name,
    extract(isodow from d)::int                   as iso_day_of_week,
    extract(isodow from d)::int in (6, 7)         as is_weekend
from bounds,
    generate_series(bounds.first_day, bounds.last_day, interval '1 day') as d

