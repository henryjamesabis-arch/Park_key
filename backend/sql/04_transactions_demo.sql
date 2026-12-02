-- ParkKeys: transaction demonstration (ACID). Run with:  psql "$OWNER_URL" -f sql/04_transactions_demo.sql
-- Everything here is undone at the end, your data is not changed.
\set ON_ERROR_STOP off
\echo '=== 1) COMMIT: add a route and a log line together, both are saved'
BEGIN;
INSERT INTO routes (name) VALUES ('Demo Route') RETURNING id, name;
INSERT INTO log (text) VALUES ('Added route Demo Route');
COMMIT;
SELECT id, name FROM routes WHERE name = 'Demo Route';

\echo '=== 2) ROLLBACK: change is visible inside the transaction, gone after ROLLBACK'
BEGIN;
UPDATE routes SET name = 'TEMP NAME' WHERE name = 'Demo Route';
SELECT name AS inside_transaction FROM routes WHERE name = 'TEMP NAME';
ROLLBACK;
SELECT name AS after_rollback FROM routes WHERE name IN ('TEMP NAME', 'Demo Route');

\echo '=== 3) Atomicity: second statement breaks a CHECK rule, the first one is rolled back too'
BEGIN;
INSERT INTO routes (name) VALUES ('Half Saved Route');
INSERT INTO users (first_name, family_name, username, password_hash, email, role, status)
VALUES ('Bad', 'Row', 'bad_user', 'x', 'bad@example.com', 'hacker', 'active');
COMMIT;
SELECT count(*) AS half_saved_routes FROM routes WHERE name = 'Half Saved Route';

\echo '=== 4) SAVEPOINT: undo only a part of the work'
BEGIN;
INSERT INTO routes (name) VALUES ('Keep Me');
SAVEPOINT before_mistake;
INSERT INTO routes (name) VALUES ('Mistake');
ROLLBACK TO SAVEPOINT before_mistake;
COMMIT;
SELECT name FROM routes WHERE name IN ('Keep Me', 'Mistake');

\echo '=== 5) Integrity rules: one waiting entry per driver (partial unique index)'
BEGIN;
INSERT INTO users (first_name, family_name, username, password_hash, email, role, status, plate_number)
VALUES ('Demo', 'Driver', 'demo_driver', 'x', 'demo.driver@example.com', 'driver', 'active', 'ABC 123');
INSERT INTO queue (route_id, driver_id, position_at_join, queue_len_at_join)
SELECT r.id, u.id, 0, 1 FROM routes r, users u WHERE r.name = 'Demo Route' AND u.username = 'demo_driver';
INSERT INTO queue (route_id, driver_id, position_at_join, queue_len_at_join)
SELECT r.id, u.id, 1, 2 FROM routes r, users u WHERE r.name = 'Demo Route' AND u.username = 'demo_driver';
ROLLBACK;

\echo '=== 6) Clean up the demo data'
DELETE FROM routes WHERE name IN ('Demo Route', 'Keep Me');
DELETE FROM log WHERE text = 'Added route Demo Route';
DELETE FROM audit_log WHERE new_data ->> 'name' IN ('Demo Route', 'Keep Me', 'TEMP NAME') OR old_data ->> 'name' IN ('Demo Route', 'Keep Me', 'TEMP NAME');
SELECT count(*) AS demo_rows_left FROM routes WHERE name IN ('Demo Route', 'Keep Me', 'Half Saved Route', 'Mistake');

-- Concurrency note (two sessions): in session A run  BEGIN; SELECT fn_call_next(1);  (do not commit)
-- in session B run  SELECT fn_call_next(1);  -> B serves the NEXT driver, never the same one (SKIP LOCKED).
