-- ParkKeys: SQL showcase (joins, subqueries, CTEs, window functions, aggregates, DML)
-- psql "$OWNER_URL" -f sql/06_queries_showcase.sql        (everything that changes data is rolled back)

\echo '=== 1) JOIN (3 tables): who is waiting where, in order'
SELECT r.name AS route, u.first_name || ' ' || u.family_name AS driver, u.plate_number, q.joined_at
FROM queue q
JOIN routes r ON r.id = q.route_id
JOIN users  u ON u.id = q.driver_id
WHERE q.status = 'waiting'
ORDER BY r.name, q.id;

\echo '=== 2) LEFT JOIN + aggregate: how many drivers per route (including routes with none)'
SELECT r.name AS route, COUNT(u.id) AS drivers
FROM routes r
LEFT JOIN users u ON u.route_id = r.id AND u.role = 'driver' AND u.status = 'active'
GROUP BY r.name
ORDER BY drivers DESC, r.name;

\echo '=== 3) SUBQUERY (NOT EXISTS): active drivers who are NOT in any queue right now'
SELECT u.id, u.first_name, u.family_name, u.plate_number
FROM users u
WHERE u.role = 'driver' AND u.status = 'active'
  AND NOT EXISTS (SELECT 1 FROM queue q WHERE q.driver_id = u.id AND q.status = 'waiting');

\echo '=== 4) SUBQUERY (scalar): finished trips that waited longer than the overall average'
SELECT route_id, hour, wait_minutes
FROM samples
WHERE wait_minutes > (SELECT AVG(wait_minutes) FROM samples)
ORDER BY wait_minutes DESC
LIMIT 10;

\echo '=== 5) CTE + HAVING: routes whose average wait is above the overall average (feeds the ML model)'
WITH per_route AS (
  SELECT route_id, COUNT(*) AS trips, AVG(wait_minutes) AS avg_wait
  FROM samples GROUP BY route_id
)
SELECT r.name, p.trips, ROUND(p.avg_wait::numeric, 1) AS avg_wait_min
FROM per_route p JOIN routes r ON r.id = p.route_id
WHERE p.avg_wait > (SELECT AVG(wait_minutes) FROM samples)
ORDER BY p.avg_wait DESC;

\echo '=== 6) WINDOW function: rank of every waiting driver inside its route'
SELECT r.name AS route, u.family_name AS driver,
       RANK() OVER (PARTITION BY q.route_id ORDER BY q.id) AS place,
       COUNT(*) OVER (PARTITION BY q.route_id)             AS total_in_route
FROM queue q JOIN routes r ON r.id = q.route_id JOIN users u ON u.id = q.driver_id
WHERE q.status = 'waiting';

\echo '=== 7) Busiest hours (GROUP BY + ORDER BY) = what the demand chart shows'
SELECT hour, COUNT(*) AS trips, ROUND(AVG(wait_minutes)::numeric, 1) AS avg_wait
FROM samples GROUP BY hour ORDER BY trips DESC, hour LIMIT 5;

\echo '=== 8) DML (INSERT / UPDATE / DELETE) inside a transaction, then ROLLBACK'
BEGIN;
INSERT INTO routes (name) VALUES ('Showcase Route') RETURNING id, name;
UPDATE routes SET is_open = FALSE WHERE name = 'Showcase Route' RETURNING id, name, is_open;
DELETE FROM routes WHERE name = 'Showcase Route' RETURNING id;
ROLLBACK;

\echo '=== 9) Views, function and procedure'
SELECT * FROM v_route_summary ORDER BY route_id;
SELECT fn_avg_wait(id, 365) AS avg_wait_last_year, name FROM routes ORDER BY id LIMIT 3;
CALL sp_cleanup_old_codes(24 * 365);
