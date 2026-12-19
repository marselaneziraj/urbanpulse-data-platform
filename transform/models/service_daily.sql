select created_at::date as service_day, borough, agency, problem,
       count(*) as requests, count(hours) as timed_closures,
       sum(hours) as total_hours,
       percentile_cont(0.5) within group (order by hours) as median_hours
from {{ source('raw','request') }}
group by 1,2,3,4
