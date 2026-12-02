# Park Keys — Database (PostgreSQL)

## 1. Architecture

```
Flutter Web / Android ──HTTPS+JSON──▶ FastAPI (backend/app) ──SQLAlchemy, bound parameters──▶ PostgreSQL
        (frontend/)                    routers → services → models                              (backend/sql/*.sql)
```

* **PostgreSQL is the only store.** Every request reads and writes it directly; there is no in-memory copy and no JSON file.
* Each request is **one transaction**: the router changes rows and calls `db.commit()` once. If anything raises, the session
  is rolled back (`get_db` in `app/database.py`), so a half-finished change never reaches the database.
* All values are **bound parameters** (SQLAlchemy). Raw SQL is only used for fixed statements (`fn_call_next`, the report view).
* Admin "next driver" calls the stored function **`fn_call_next(route)`** (`FOR UPDATE SKIP LOCKED`): two admins pressing
  the button at the same time can never serve the same driver. The report endpoint reads the **view `v_route_summary`**.
* The schema is created from `backend/sql/01_schema.sql` and `backend/sql/02_views_functions_triggers.sql` the first time the API starts with an owner role,
  or by hand with `psql` (section 7). Unit tests use a throw-away SQLite file built from the ORM models instead.

## 2. ERD

```mermaid
erDiagram
  ROUTES  ||--o{ USERS   : "route_id (driver's route)"
  ROUTES  ||--o{ USERS   : "favorite_route_id (passenger)"
  ROUTES  ||--o{ QUEUE   : has
  ROUTES  ||--o{ SPOTS   : has
  ROUTES  ||--o{ SAMPLES : "wait history"
  USERS   ||--o{ QUEUE   : "driver_id"
  USERS   ||--o{ SPOTS   : "driver_id"

  ROUTES  { bigint id PK  text name UK  boolean is_open }
  USERS   { bigint id PK  text username UK  text email UK  text role  text status  text plate_number  bigint route_id FK  bigint favorite_route_id FK  timestamptz created_at }
  QUEUE   { bigint id PK  bigint route_id FK  bigint driver_id FK  text status  timestamptz joined_at  timestamptz ended_at  int position_at_join  int queue_len_at_join }
  SPOTS   { bigint id PK  bigint driver_id FK  bigint route_id FK  text status  timestamptz created_at }
  SAMPLES { bigint id PK  bigint route_id FK  int hour  int dow  int position  int queue_len  double wait_minutes  timestamptz created_at }
  OTP     { bigint id PK  text email  text purpose  text code_hash  int attempts  boolean used  timestamptz created_at }
  LOG     { bigint id PK  text text  timestamptz created_at }
  AUDIT_LOG { bigint id PK  text table_name  bigint row_id  text action  jsonb old_data  jsonb new_data  text changed_by  timestamptz changed_at }
```
`otp` is keyed by e-mail (the person does not have an account yet while registering), so it has no foreign key.
`audit_log` is filled by triggers only.

## 3. Data dictionary (short)

| Table | Purpose | Key rules |
|---|---|---|
| `routes` | The tricycle routes | name unique (case-insensitive) |
| `users` | Passengers (`user`), drivers (`driver`), admin | role/status CHECK; unique username (case-insensitive) and e-mail; a driver must have a plate number; `password_hash` = bcrypt |
| `queue` | A driver's place in a route queue | **one `waiting` entry per driver** (partial unique index); status `waiting/served/left/removed`; a finished entry must have `ended_at` |
| `spots` | A driver's request to join the queue (admin confirms ₱10) | one `pending` request per driver |
| `otp` | E-mail codes (register / login / reset) | only a **hash** of the code is stored; attempts counter |
| `log` | Admin activity feed shown in the app | — |
| `samples` | Finished waits used to train the wait-time model | hour 0–23, dow 0–6, wait ≥ 0 |
| `audit_log` | Who changed what in `users` / `routes` | written by trigger, password hash is never copied |

Deleting: user → their `queue` and `spots` rows are deleted (CASCADE). Route → its queue/spots/samples are deleted
and `users.route_id / favorite_route_id` become NULL (SET NULL). Foreign keys are `DEFERRABLE`, so one transaction can
change parents and children in any order.

## 4. Normalization
* **1NF** – every column holds one value (no lists); names are split into first/middle/family.
* **2NF** – every table has a single-column primary key, so no partial dependencies.
* **3NF** – route names live only in `routes`; queue/spot rows point to them by id. Driver name/plate live only in `users`.
  Derived values (queue position, estimated wait) are **not stored**: they come from the view `v_queue_live` / the ML model.
* Intentional denormalization: `queue.position_at_join` and `queue_len_at_join` are *history* (the situation when the driver
  joined), needed as training data for the ML model, so they must not change later.

## 5. Advanced SQL (backend/sql/02_views_functions_triggers.sql)
| Object | What it does |
|---|---|
| `v_queue_live` | queue position per route with `ROW_NUMBER()` / `COUNT() OVER (PARTITION BY route)` |
| `v_route_summary` | CTEs: drivers waiting + real average wait per route |
| `v_users_public` | users without password hash / e-mail (for the report role) |
| `fn_avg_wait(route, days)` | average wait of a route |
| `fn_call_next(route)` | serves the first driver; `FOR UPDATE SKIP LOCKED` so two admins can never serve the same driver |
| trigger `audit_users`, `audit_routes` | row-level audit trail (INSERT/UPDATE/DELETE) |
| trigger `queue_end` | a queue entry that stops waiting always gets `ended_at` |
| procedure `sp_cleanup_old_codes(hours)` | maintenance: removes old e-mail codes (`CALL sp_cleanup_old_codes(24);`). Owner only |

Ready-made demo queries (JOIN, LEFT JOIN, subqueries, CTE, window functions, DML): `backend/sql/06_queries_showcase.sql`.

## 6. Security (backend/sql/03_security_roles.sql)
* `parkkeys_app` (used by the API): SELECT/INSERT/UPDATE/DELETE on the 7 data tables only. **No DROP/ALTER/CREATE.**
* `parkkeys_report`: read-only, **only the views** (cannot read `users`, hashes, e-mails, codes).
* `PUBLIC` has no privileges. Passwords in the app are bcrypt-hashed; e-mail codes are stored as HMAC hashes.
* Queries use bound parameters. Change the three `CHANGE_ME` passwords and use the `parkkeys_app` role in `DATABASE_URL`.

## 7. How to run it
```bash
createdb parkkeys
psql parkkeys -f backend/sql/01_schema.sql
psql parkkeys -f backend/sql/02_views_functions_triggers.sql
psql parkkeys -f backend/sql/03_security_roles.sql       # then: ALTER ROLE parkkeys_app PASSWORD '...'
# backend/.env:  DATABASE_URL=postgresql://parkkeys_app:YOUR_PASSWORD@127.0.0.1:5432/parkkeys
cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload
```
On the first start the API creates the 6 default routes and the admin account (from `.env`).

Demos for the defense: `04_transactions_demo.sql` (COMMIT, ROLLBACK, savepoint, constraint failure),
`05_performance_explain.sql` (EXPLAIN ANALYZE with and without an index) and `06_queries_showcase.sql` (JOIN, subquery, CTE, window, DML).

## 8. Backup, restore and maintenance
```bash
DATABASE_URL=postgresql://owner:pw@host/parkkeys ./backend/sql/backup.sh              # -> backups/parkkeys_YYYYMMDD_HHMMSS.dump
DATABASE_URL=postgresql://owner:pw@host/parkkeys ./backend/sql/restore.sh backups/parkkeys_....dump   # stop the API first
PGUSER=postgres PGPASSWORD=... ./backend/sql/restore_test.sh                           # backup -> separate test DB -> row counts
```
`restore_test.sh` is the demonstration for the panel: it restores into `parkkeys_restore_test` and compares row counts per table.
Full recovery plan and maintenance schedule: `docs/RECOVERY_PLAN.md`.

## 9. Honest limitations
* One API instance only: the live-update counter (`app/live.py`) and the login lock-out counters live in memory. The data does not.
* The queue logic (estimates) runs in Python; `fn_call_next` and the views are used for calling the next driver and for reports.
* Free hosting (Render free tier) sleeps after inactivity: the first request after a pause is slow.
