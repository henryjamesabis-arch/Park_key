"""Auth guards: 401 = not logged in, 403 = wrong role."""
from fastapi import Depends, Header
from sqlalchemy.orm import Session

from .database import get_db
from .models import User
from .security import read_token
from .services import err


def current_user(authorization: str = Header(default=""), db: Session = Depends(get_db)) -> User:
    if not authorization.lower().startswith("bearer "):
        raise err(401, "Please log in.")
    uid = read_token(authorization[7:].strip(), "access")
    if uid is None:
        raise err(401, "Session expired. Please log in again.")
    u = db.get(User, uid)
    if u is None:
        raise err(401, "This account is no longer available.")
    return u


def require_admin(u: User = Depends(current_user)) -> User:
    if u.role != "admin":
        raise err(403, "Admins only.")
    return u


def require_driver(u: User = Depends(current_user)) -> User:
    if u.role != "driver":
        raise err(403, "Drivers only.")
    return u
