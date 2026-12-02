# Requirements map — what the panel scores, where it is, how to show it

Legend: ✅ in the repo · 🟡 you must do or fill in (cannot be done by code)

## IT 110 — Web Systems and Technologies
| Criterion (pts) | Evidence | Show it | |
|---|---|---|---|
| Functional requirements (15) | roles passenger / driver / admin, queue, approvals, ML estimate | register → approve driver → request spot → confirm → next | ✅ |
| Architecture (15) | **Flutter → FastAPI → PostgreSQL → REST/JSON → Flutter** (`docs/DATABASE.md` §1, `/docs`) | live demo; change in app → `SELECT` in psql | ✅ |
| CRUD + data processing (10) | `/admin/routes`, `/me/favorite`, `/admin/drivers`, `/admin/passengers`, queue, validation, `/admin/reports/routes` | smoke test lines + the app | ✅ |
| Auth / authorization / security (10) | bcrypt, JWT, e-mail code, remember-me, lock-out (429), 401/403, hashed codes, validation, env secrets | `pytest`, 403 demo, `parkkeys_app` role | ✅ |
| UI / usability (10) | Flutter screens, light/dark, loading/empty/error states | open each screen once; stop API → readable error | ✅ |
| Specialized feature (10) | **ML wait-time model** (`app/ml.py`) + Gmail notifications | Admin → ML card → Retrain; `/health` shows model | ✅ |
| Testing + deployment (10) | `pytest`, smoke test, CI, `docs/TESTING.md`, `render.yaml` | run `pytest` live; show green Actions; open live URL | 🟡 deploy + fill test results |
| Documentation / methodology / Git (10) | `README`, `docs/*`, `CHANGELOG`, `docs/METHODOLOGY.md`, GitHub | open the repo and commit history | 🟡 fill `[TEAM]`, keep committing |
| Presentation (10) | each member explains their own module | `docs/METHODOLOGY.md` roles table | 🟡 |

## IT 108 — Advanced Database Management System
| Criterion (pts) | Evidence | Show it | |
|---|---|---|---|
| Design + normalization (15) | ERD, data dictionary, 1NF–3NF in `docs/DATABASE.md`; `sql/01_schema.sql` | ERD, then `\dt`, `\d queue` | ✅ |
| SQL + advanced features (15) | `sql/02` (views, function, triggers, procedure), `sql/06` (JOIN, subquery, CTE, window) | run `06_queries_showcase.sql`; explain which API feature uses which object | ✅ |
| Integrity + transactions (10) | CHECKs, FKs, partial unique indexes, `sql/04_transactions_demo.sql`, one-transaction-per-request in `get_db` | COMMIT demo, ROLLBACK demo, constraint failure | ✅ |
| Database security (10) | `sql/03_security_roles.sql` (GRANT/REVOKE), bound parameters, `.env` | as `parkkeys_app`: `DROP TABLE users` → denied; report role cannot read `users` | ✅ |
| Performance (10) | `sql/05_performance_explain.sql` | index vs no index | ✅ |
| Backup / recovery / maintenance (10) | `sql/backup.sh`, `restore.sh`, `restore_test.sh`, `docs/RECOVERY_PLAN.md` | run `restore_test.sh` live | 🟡 run once, keep a `.dump` to show |
| FastAPI–PostgreSQL integration (15) | `app/routers/*`, `fn_call_next`, `v_route_summary` | create route in app → `SELECT * FROM routes` | ✅ |
| Documentation + version control (5) | `docs/`, `backend/sql/`, GitHub | | 🟡 commit history |
| Presentation (10) | live DB demo | `docs/TESTING.md` DB table | 🟡 |

## Before submission (checklist)
- [ ] Old Gmail App Password **revoked**; new one only in Render / local `.env`
- [ ] Admin password changed; `SECRET_KEY` generated; `DEMO_MODE=false` on the hosted API
- [ ] `git status` shows no `.env`; repo is clean of secrets
- [ ] API live on Render, `/health` shows `database: up`; web live on GitHub Pages; APK installed on a phone
- [ ] `pytest -q` green locally and Actions green
- [ ] `restore_test.sh` run once; a `.dump` file ready to show
- [ ] `docs/METHODOLOGY.md` `[TEAM]` blanks filled honestly; manual test table in `docs/TESTING.md` filled
