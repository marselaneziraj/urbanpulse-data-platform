CREATE TABLE IF NOT EXISTS agency (code TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS problem (name TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS borough (name TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS request (
    id TEXT PRIMARY KEY,
    created_at TIMESTAMP NOT NULL,
    closed_at TIMESTAMP,
    agency TEXT NOT NULL REFERENCES agency(code),
    problem TEXT NOT NULL REFERENCES problem(name),
    borough TEXT NOT NULL REFERENCES borough(name),
    status TEXT NOT NULL,
    lat REAL, lon REAL,
    hours DOUBLE PRECISION CHECK(hours >= 0),
    CHECK ((lat IS NULL AND lon IS NULL) OR
           (lat IS NOT NULL AND lon IS NOT NULL AND lat BETWEEN 40.45 AND 40.95 AND lon BETWEEN -74.30 AND -73.65))
);
CREATE INDEX IF NOT EXISTS request_time ON request(created_at);
CREATE INDEX IF NOT EXISTS request_area ON request(borough, problem);
CREATE OR REPLACE VIEW daily_volume AS
SELECT substr(CAST(created_at AS TEXT),1,10) AS service_day, borough, problem, agency,
       COUNT(*) AS requests, COUNT(hours) AS timed_closures, SUM(hours) AS total_hours
FROM request GROUP BY 1,2,3,4;
