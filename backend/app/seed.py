"""First-start data: default routes and the admin account (admins cannot register in the app)."""
import logging

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config import settings
from .models import Route, User
from .security import hash_password

log = logging.getLogger("parkkeys")
DEFAULT_ROUTES = ["Del Pilar", "Mabini", "Tolosa", "Soriano", "Sanghan", "Calibrean"]


def seed(db: Session) -> None:
    if settings.SEED_ROUTES and not db.scalar(select(func.count()).select_from(Route)):
        db.add_all(Route(name=n, is_open=True) for n in DEFAULT_ROUTES)
        db.commit()
    if db.scalars(select(User).where(User.role == "admin")).first():
        return
    if len(settings.ADMIN_PASSWORD) < 8:
        log.warning("No admin account yet. Set ADMIN_USERNAME / ADMIN_PASSWORD / ADMIN_EMAIL and restart.")
        return
    db.add(User(first_name="Park", middle_name="", family_name="Admin", username=settings.ADMIN_USERNAME,
                password_hash=hash_password(settings.ADMIN_PASSWORD), email=settings.ADMIN_EMAIL.lower(),
                role="admin", status="active"))
    db.commit()
    log.warning('Admin account created: username "%s".', settings.ADMIN_USERNAME)
