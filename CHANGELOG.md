# Park Key changelog

## v2.0 — FastAPI backend
- **Backend rewritten in Python / FastAPI** (was Dart/shelf). Same REST endpoints and JSON shapes, so the Flutter app works unchanged.
- PostgreSQL is read and written directly through SQLAlchemy (the in-memory copy and JSON-file mode are gone).
- Admin "next driver" uses the stored function `fn_call_next`; new report endpoint reads the view `v_route_summary`.
- ML wait-time model now uses scikit-learn (Ridge regression).
- Added: pytest suite, `tools/smoke_test.py`, GitHub Actions CI (tests + SQL on PostgreSQL), Dockerfile, Render blueprint.
- Added: `restore_test.sh`, `docs/RECOVERY_PLAN.md`, `docs/DEPLOYMENT.md`, `docs/APK_GUIDE.md`, `docs/REQUIREMENTS_MAP.md`.
- Security: `.env.example` contains empty placeholders only; the server refuses to start with a `SECRET_KEY` shorter than 32 characters.

## Earlier versions (v1–v7.5)
Dart backend: auth with e-mail codes, remember-me, forgot password, queue, admin, ML, PostgreSQL support, Android icon/APK workflow.
