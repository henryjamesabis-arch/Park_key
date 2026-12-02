-- ParkKeys: index / EXPLAIN demonstration. Run with:  psql "$OWNER_URL" -f sql/05_performance_explain.sql
-- Adds 100,000 fake wait samples INSIDE a transaction and rolls it back at the end, so nothing stays.
BEGIN;
-- 500 fake routes, and the 100,000 samples spread over them (about 200 per route), like real history would be
INSERT INTO routes (name) SELECT 'Perf route ' || g FROM generate_series(1, 500) g;
INSERT INTO samples (route_id, hour, dow, position, queue_len, wait_minutes, created_at)
SELECT r.id, (g % 24), (g % 7), (g % 5), (g % 5) + 1, (g % 40)::float, now() - (g % 90) * interval '1 day'
FROM generate_series(1, 100000) g
JOIN (SELECT id, row_number() OVER (ORDER BY id) AS n FROM routes WHERE name LIKE 'Perf route %') r ON r.n = (g % 500) + 1;
ANALYZE samples;
SELECT id AS perf_route FROM routes WHERE name = 'Perf route 7' \gset

\echo '=== A) route filter WITH the index ix_samples_route'
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF) SELECT avg(wait_minutes) FROM samples WHERE route_id = :perf_route;

\echo '=== B) the same query WITHOUT the index (index dropped inside this transaction only)'
DROP INDEX ix_samples_route;
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF) SELECT avg(wait_minutes) FROM samples WHERE route_id = :perf_route;

\echo '=== C) login lookup by username uses the case-insensitive unique index'
SET LOCAL enable_seqscan = off;
EXPLAIN (ANALYZE, COSTS OFF) SELECT id FROM users WHERE lower(username) = 'admin';

\echo '=== D) live queue view'
EXPLAIN (ANALYZE, COSTS OFF) SELECT * FROM v_queue_live WHERE route_id = :perf_route;
ROLLBACK;
