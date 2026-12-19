-- Which three problems drive the most requests in each borough?
WITH totals AS (
    SELECT borough, problem, count(*) AS n
    FROM request GROUP BY borough, problem
), ranked AS (
    SELECT *, row_number() OVER (PARTITION BY borough ORDER BY n DESC, problem) AS position,
        100.0 * n / sum(n) OVER (PARTITION BY borough) AS share_pct
    FROM totals
)
SELECT * FROM ranked WHERE position <= 3 ORDER BY borough, position;

-- Compare each day to the same weekday last week for continuous citywide coverage.
WITH volume AS (
    SELECT service_day, sum(requests) AS n FROM daily_volume GROUP BY service_day
)
SELECT service_day, n, n - lag(n, 7) OVER (ORDER BY service_day) AS weekly_change
FROM volume ORDER BY service_day;
