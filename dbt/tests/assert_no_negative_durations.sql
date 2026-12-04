-- Fails (returns rows) if any trip has a negative duration.
select ride_id, duration_seconds
from {{ ref('fct_trips') }}
where duration_seconds < 0
