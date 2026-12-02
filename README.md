# Park Key — Community Tricycle Queue System

**Flutter Web / Android → FastAPI (REST + JSON) → PostgreSQL → REST API → Flutter**

Passengers see live tricycle queues and an ML wait-time estimate; drivers apply (admin approves), request a spot and wait in line;
the admin runs the queue. Courses: **IT 110** (Web Systems and Technologies) and **IT 108** (Advanced Database Management System).

```
Park_key/
├── backend/               FastAPI + SQLAlchemy + PostgreSQL
│   ├── app/               main.py, routers/ (auth, public, passenger, driver, admin), services, ml, security, emailer
│   ├── sql/               01 schema · 02 views/functions/triggers · 03 roles · 04 transactions · 05 EXPLAIN · 06 showcase · backup/restore
│   ├── tests/             pytest (unit + API)        tools/smoke_test.py (live API check)
│   └── Dockerfile · requirements.txt · .env.example
├── frontend/              Flutter app (web + Android APK)
├── docs/                  DATABASE · TESTING · DEPLOYMENT · APK_GUIDE · RECOVERY_PLAN · METHODOLOGY · REQUIREMENTS_MAP
├── .github/workflows/     ci.yml (tests) · deploy-web.yml (GitHub Pages) · build-apk.yml (Android)
└── render.yaml            API hosting blueprint
```

**Group:** Henry James Abis · Joseph Denver Chavez · Vannesa Jhoie Recio · Via Escobido

## Run it on your PC (2 terminals)

**0. Database (once)** — install PostgreSQL 16, then:
```bash
createdb parkkeys
psql parkkeys -f backend/sql/01_schema.sql
psql parkkeys -f backend/sql/02_views_functions_triggers.sql
psql parkkeys -f backend/sql/03_security_roles.sql
psql parkkeys -c "ALTER ROLE parkkeys_app PASSWORD 'choose-a-strong-one'"
```

**1. API**
```bash
cd backend
python -m venv .venv && .venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
copy .env.example .env                                   # Mac/Linux: cp .env.example .env  -> then edit .env
uvicorn app.main:app --reload --port 8000
```
Open http://127.0.0.1:8000/docs for the interactive API documentation.
Minimum `.env`: `SECRET_KEY` (32+ chars), `DATABASE_URL=postgresql://parkkeys_app:choose-a-strong-one@127.0.0.1:5432/parkkeys`,
`ADMIN_PASSWORD`, `ADMIN_EMAIL`. Leave `SMTP_USER` empty and the e-mail codes print in this terminal.

**2. App**
```bash
cd frontend
flutter pub get
flutter run -d chrome          # talks to http://127.0.0.1:8000 by default
```

## Accounts
| Role | How |
|---|---|
| Passenger | Register in the app (e-mail code). Active at once. |
| Driver | Register with a plate number and route. Waits for admin approval. |
| Admin | Not on the register page. Created from `ADMIN_*` in `.env` at first start. |

## Features
* E-mail code at registration and login, **Remember me = exactly 3 days**, forgot password, lock-out after 5 wrong passwords.
* Roles + protected endpoints (401 not logged in, 403 wrong role), bcrypt passwords, JWT, hashed e-mail codes.
* Live queue updates without refresh (long-poll `/live/wait`).
* Admin: approve/reject/suspend drivers, confirm spot requests, call next driver, add/delete routes/drivers/passengers, activity log, per-route report.
* **Specialized feature: machine learning** — Ridge regression predicts the wait time; "Retrain" blends in real waits (`app/ml.py`). E-mail notifications via Gmail.
* **Database (IT 108):** constraints, partial unique indexes, views, window functions, CTEs, function with `SKIP LOCKED`, triggers (audit trail), stored procedure, roles with GRANT/REVOKE, EXPLAIN demo, backup + restore test.

## Tests
```bash
cd backend && pytest -q                                      # unit + API tests
python tools/smoke_test.py                                   # live API check (server running, DEMO_MODE=true)
```
See `docs/TESTING.md`. Hosting: `docs/DEPLOYMENT.md`. Android app: `docs/APK_GUIDE.md`. Rubric mapping: `docs/REQUIREMENTS_MAP.md`.

## Security notes
Real secrets live only in `backend/.env` (git-ignored) or in the hosting dashboard. `.env.example` has empty placeholders only.
Never set `DEMO_MODE=true` on the hosted server.
