"""Engine, session and first-run schema creation.

PostgreSQL is the real database: the schema lives in sql/01_schema.sql (+ views, functions and
triggers in sql/02_...). The ORM only maps to those tables. For unit tests a throw-away SQLite
database is created from the ORM models instead (see tests/conftest.py).
"""
from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker

from .config import settings

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"

if not settings.DATABASE_URL:
    raise RuntimeError("DATABASE_URL is empty. Set it in backend/.env (see .env.example).")

_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True, connect_args=_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def is_postgres() -> bool:
    return engine.dialect.name == "postgresql"


def get_db():
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_db() -> None:
    """Create tables if they do not exist yet (first start)."""
    from .models import Base

    if inspect(engine).has_table("users"):
        return
    if is_postgres():
        # Needs a role that may CREATE (the owner). The restricted app role cannot: run the sql files by hand,
        # see docs/DATABASE.md.
        with engine.begin() as conn:
            for name in ("01_schema.sql", "02_views_functions_triggers.sql"):
                conn.exec_driver_sql((SQL_DIR / name).read_text(encoding="utf-8").replace("%", "%%"))
    else:
        Base.metadata.create_all(engine)


def ping() -> bool:
    try:
        with engine.connect() as c:
            c.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
