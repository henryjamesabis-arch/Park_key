# Park Key — Testing

## Automated (backend/tests) — `cd backend && pytest -q`
| File | What it proves |
|---|---|
| `test_session_plan.py` | "Remember me" = exactly 3 days; logging in again does not extend it; a session never outlives it; an expired device needs a new code |
| `test_security.py` | bcrypt hash/verify, password rules, code hashes (not plain), token types not interchangeable, expired token rejected, remembered device dies after a password change |
| `test_api.py` | health, register/login/me, validation messages, duplicate e-mail/username, wrong code, **lock-out 429**, **SQL-injection text is only a value**, **401/403 role protection**, remember-me + reset, forgot does not reveal accounts, full driver queue flow (approve → request → confirm → next → ML sample), suspend, route CRUD + case-insensitive duplicate, favorite route, delete own account, admin report, live version |

Unit/API tests use a throw-away SQLite file built from the ORM models. **GitHub Actions** (`ci.yml`) also loads every SQL script into a real
PostgreSQL 16 and runs `tools/smoke_test.py` against the API on PostgreSQL.

## API smoke test against a live server
```powershell
cd backend
# server running with DEMO_MODE=true (local only)
$env:ADMIN_PASS="<admin password>"
python tools/smoke_test.py                       # or: python tools/smoke_test.py https://YOUR-API
```
Expected last line: `ALL CHECKS PASSED`.

## Database tests (IT 108)
| Script | Shows |
|---|---|
| `sql/04_transactions_demo.sql` | COMMIT, ROLLBACK, SAVEPOINT, CHECK-rule failure rolls the whole transaction back |
| `sql/05_performance_explain.sql` | EXPLAIN ANALYZE with and without the index |
| `sql/06_queries_showcase.sql` | JOIN, subquery, CTE, window functions, view, function, procedure |
| `sql/restore_test.sh` | backup → restore into a separate database → row counts match |

## Browser / acceptance / security checklist — fill the Result column during the defense
| # | Case | Steps | Expected | Result |
|---|---|---|---|---|
| 1 | Register passenger | e-mail code → register | account created, row in `users` | |
| 2 | Driver needs approval | register driver | status `pending`, cannot request a spot (403) | |
| 3 | Admin approves driver | Admin → Approve | `users.status = active` | |
| 4 | Request + confirm spot | driver requests, admin confirms | row in `queue`, position 1 | |
| 5 | Call next | admin "next" | entry `served`, row added to `samples` | |
| 6 | Wrong password x5 | login | HTTP 429 for 30 s | |
| 7 | Wrong e-mail code x5 | login | code blocked | |
| 8 | Remember me | tick, verify code, log out/in within 3 days | no code asked | |
| 9 | Password reset | forgot password | remembered devices stop working | |
| 10 | Role protection | open `/admin/overview` with a passenger token | 403 | |
| 11 | Delete route | admin deletes route | its queue/spots/samples gone in PostgreSQL | |
| 12 | DB check | `psql -c "SELECT * FROM v_queue_live"` | matches the app screen | |
| 13 | Chrome + Edge + phone width | open the web app | layout works, no console errors | |
| 14 | Server down | stop the API, use the app | readable error ("Cannot reach the server") | |
| 15 | Android APK | install on a phone, log in | same data as the web app | |
