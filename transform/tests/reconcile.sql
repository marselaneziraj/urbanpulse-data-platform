select 1 as mismatch
where (select sum(requests) from {{ ref('service_daily') }})
   is distinct from (select count(*) from {{ source('raw','request') }})
