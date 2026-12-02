"""Passwords (bcrypt), e-mail code hashes (HMAC) and signed tokens (JWT)."""
import hashlib
import hmac
import re
import secrets
import time

import bcrypt
import jwt

from .config import settings

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")
PLATE_RE = re.compile(r"^[A-Z0-9][A-Z0-9 \-]{3,11}$")


def now_sec() -> int:
    return int(time.time())


def _pw(pw: str) -> bytes:
    return pw.encode("utf-8")[:72]  # bcrypt only reads the first 72 bytes


def hash_password(pw: str) -> str:
    return bcrypt.hashpw(_pw(pw), bcrypt.gensalt(rounds=settings.BCRYPT_ROUNDS)).decode()


def verify_password(pw: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(_pw(pw), hashed.encode())
    except ValueError:
        return False


_DUMMY: str | None = None


def burn_time(pw: str) -> None:
    """Unknown username and wrong password should take the same time."""
    global _DUMMY
    if _DUMMY is None:
        _DUMMY = hash_password("not-a-real-password")
    verify_password(pw, _DUMMY)


def valid_password(pw: str) -> bool:
    return len(pw) >= 8 and bool(re.search(r"[A-Za-z]", pw)) and bool(re.search(r"\d", pw))


def mask_email(e: str | None) -> str:
    if not e or "@" not in e:
        return ""
    name, _, domain = e.partition("@")
    return f"{name[:2]}{'•' * max(2, len(name) - 2)}@{domain}"


def new_code() -> str:
    return str(secrets.randbelow(900000) + 100000)


def hash_code(email: str, code: str) -> str:
    return hmac.new(settings.SECRET_KEY.encode(), f"{email}:{code}".encode(), hashlib.sha256).hexdigest()


def password_stamp(password_hash: str) -> str:
    """Changes whenever the password changes (ends remembered devices after a reset)."""
    return hashlib.sha256(password_hash.encode()).hexdigest()[:16]


def make_token(user_id: int, typ: str, life_seconds: int, pv: str | None = None) -> tuple[str, int]:
    exp = now_sec() + life_seconds
    payload = {"sub": str(user_id), "typ": typ, "exp": exp}
    if pv:
        payload["pv"] = pv
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256"), exp


def _decode(token: str | None) -> dict | None:
    if not token:
        return None
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None


def token_expiry(token: str | None) -> int | None:
    p = _decode(token)
    return int(p["exp"]) if p and "exp" in p else None


def read_token(token: str | None, typ: str, pv: str | None = None) -> int | None:
    """The user id inside a valid, unexpired token of this type (access | chal | trust), else None."""
    p = _decode(token)
    if not p or p.get("typ") != typ or (pv is not None and p.get("pv") != pv):
        return None
    try:
        return int(p["sub"])
    except (KeyError, ValueError):
        return None
