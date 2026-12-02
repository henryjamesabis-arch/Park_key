"""Register, login (password -> e-mail code unless the device is remembered), forgot password."""
from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..emailer import send_code_email
from ..models import Otp, Route, User, aware, utcnow
from ..schemas import (ForgotIn, LoginIn, RegisterIn, ResendIn, ResetIn, SendCodeIn, VerifyIn)
from ..security import (EMAIL_RE, PLATE_RE, USERNAME_RE, burn_time, hash_code, hash_password, make_token, new_code,
                        now_sec, password_stamp, read_token, token_expiry, valid_password, verify_password, mask_email)
from ..services import add_log, err, find_user_ci, name_of, user_out
from ..session_plan import plan_session

router = APIRouter(tags=["auth"])

CODE_MINUTES, RESEND_SECONDS, MAX_ATTEMPTS = 10, 30, 5
failed_logins: dict[str, list[int]] = {}  # username -> [count, locked_until_seconds]


def _issue_code(db: Session, bg: BackgroundTasks, email: str, purpose: str, cooldown: int = RESEND_SECONDS) -> str:
    since = utcnow() - timedelta(minutes=CODE_MINUTES)
    recent = [o for o in db.scalars(
        select(Otp).where(Otp.email == email, Otp.purpose == purpose).order_by(Otp.id)) if aware(o.created_at) > since]
    if len(recent) >= 8:
        raise err(429, "Too many codes requested. Try again in a few minutes.")
    if recent and cooldown > 0:
        wait = cooldown - int((utcnow() - aware(recent[-1].created_at)).total_seconds())
        if wait > 0:
            raise err(429, f"Please wait {wait + 1}s before requesting another code.")
    code = new_code()
    db.add(Otp(email=email, purpose=purpose, code_hash=hash_code(email, code)))
    db.commit()
    bg.add_task(send_code_email, email, code, purpose)  # sent after the answer: no waiting for Gmail
    return code


def _check_code(db: Session, email: str, purpose: str, code: str) -> None:
    rows = list(db.scalars(select(Otp).where(Otp.email == email, Otp.purpose == purpose, Otp.used.is_(False)).order_by(Otp.id)))
    if not rows:
        raise err(400, "Tap Send Code first.")
    otp = rows[-1]
    if utcnow() - aware(otp.created_at) >= timedelta(minutes=CODE_MINUTES):
        raise err(400, "Code expired. Send a new one.")
    if otp.attempts >= MAX_ATTEMPTS:
        raise err(400, "Too many wrong codes. Send a new code.")
    if otp.code_hash != hash_code(email, code.strip()):
        otp.attempts += 1
        db.commit()  # the wrong attempt is counted even though we answer with an error
        raise err(400, f"Wrong code ({otp.attempts}/{MAX_ATTEMPTS}).")
    otp.used = True


def _token_out(db: Session, user: User, remember: bool, via_trust: bool = False, trust_exp: int | None = None) -> dict:
    plan = plan_session(code_verified=not via_trust, remember_ticked=remember, now_sec=now_sec(),
                        remember_days=settings.REMEMBER_DAYS, normal_minutes=settings.TOKEN_MINUTES,
                        trust_exp_sec=trust_exp)
    if plan.access_seconds <= 0:
        raise err(401, "Your remembered login ended. Please log in again.")
    access, exp = make_token(user.id, "access", plan.access_seconds)
    trusted = (make_token(user.id, "trust", plan.access_seconds, pv=password_stamp(user.password_hash))[0]
               if plan.new_trust else None)
    return {"access_token": access, "expires_at": exp, "expires_in": plan.access_seconds,
            "user": user_out(db, user), "trusted_token": trusted}


def _demo(code: str | None) -> str | None:
    return code if settings.DEMO_MODE else None


@router.post("/auth/send-code")
def send_code(body: SendCodeIn, bg: BackgroundTasks, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    if not EMAIL_RE.match(email):
        raise err(400, "Enter a valid email address.")
    if db.scalars(select(User).where(User.email == email)).first():
        raise err(400, "That email is already registered.")
    code = _issue_code(db, bg, email, "register")
    return {"sent": True, "demo_code": _demo(code)}


@router.post("/auth/register")
def register(b: RegisterIn, db: Session = Depends(get_db)):
    fn, fam, un = b.first_name.strip(), b.family_name.strip(), b.username.strip()
    em, role = b.email.strip().lower(), (b.role or "user")
    if role not in ("user", "driver"):
        raise err(400, "Role must be passenger or driver.")
    plate = (b.plate_number or "").strip().upper()
    if role == "driver" and not PLATE_RE.match(plate):
        raise err(400, "Enter your tricycle plate number (4-12 letters or numbers).")
    reg_route = None
    if role == "driver":
        reg_route = db.get(Route, b.route_id) if b.route_id is not None else None
        if reg_route is None or not reg_route.is_open:
            raise err(400, "Choose the route you want to apply for.")
    if len(fn) < 2 or len(fam) < 2:
        raise err(400, "Please enter your first and family name.")
    if not USERNAME_RE.match(un):
        raise err(400, "Username: 3-20 letters, numbers or underscore.")
    if find_user_ci(db, un):
        raise err(400, "That username is taken.")
    if not valid_password(b.password):
        raise err(400, "Password needs 8+ characters with letters and numbers.")
    if not EMAIL_RE.match(em):
        raise err(400, "Enter a valid email address.")
    if db.scalars(select(User).where(User.email == em)).first():
        raise err(400, "That email is already registered.")
    if not b.accepted_privacy:
        raise err(400, "Please accept the privacy notice.")
    _check_code(db, em, "register", b.code)

    user = User(first_name=fn, middle_name=b.middle_name.strip(), family_name=fam, username=un,
                password_hash=hash_password(b.password), email=em, role=role,
                plate_number=plate if role == "driver" else None,
                status="pending" if role == "driver" else "active",
                route_id=reg_route.id if reg_route else None)
    db.add(user)
    db.flush()
    add_log(db, f"New {role} signed up: {name_of(user)}")
    db.commit()
    return _token_out(db, user, False)


@router.post("/auth/login")
def login(b: LoginIn, bg: BackgroundTasks, db: Session = Depends(get_db)):
    key = b.username.strip().lower()
    state = failed_logins.get(key, [0, 0])
    if now_sec() < state[1]:
        raise err(429, f"Too many attempts. Try again in {state[1] - now_sec() + 1}s.")
    user = find_user_ci(db, key)
    ok = user is not None and verify_password(b.password, user.password_hash)
    if user is None:
        burn_time(b.password)
    if not ok:
        count, until = state[0] + 1, 0
        if count >= 5:
            count, until = 0, now_sec() + 30
        failed_logins[key] = [count, until]
        raise err(401, "Wrong username or password.")
    failed_logins.pop(key, None)

    # remembered device (ticked "Remember me" earlier, still inside the 3 days) -> straight in, no code
    if read_token(b.trusted_token, "trust", pv=password_stamp(user.password_hash)) == user.id:
        return {"requires_code": False,
                "token": _token_out(db, user, b.remember_me, via_trust=True, trust_exp=token_expiry(b.trusted_token))}
    code = _issue_code(db, bg, user.email, "login", cooldown=0)
    return {"requires_code": True, "challenge": make_token(user.id, "chal", 600)[0],
            "email_masked": mask_email(user.email), "demo_code": _demo(code)}


def _challenge_user(db: Session, challenge: str) -> User:
    uid = read_token(challenge, "chal")
    user = db.get(User, uid) if uid is not None else None
    if user is None:
        raise err(401, "Login expired. Please log in again.")
    return user


@router.post("/auth/login/verify")
def login_verify(b: VerifyIn, db: Session = Depends(get_db)):
    user = _challenge_user(db, b.challenge)
    _check_code(db, user.email, "login", b.code)
    db.commit()
    return _token_out(db, user, b.remember_me)


@router.post("/auth/login/resend")
def login_resend(b: ResendIn, bg: BackgroundTasks, db: Session = Depends(get_db)):
    user = _challenge_user(db, b.challenge)
    code = _issue_code(db, bg, user.email, "login")
    return {"sent": True, "demo_code": _demo(code)}


def _find_by_identifier(db: Session, ident: str) -> User | None:
    k = ident.strip().lower()
    if not k:
        return None
    return db.scalars(select(User).where((func.lower(User.username) == k) | (User.email == k))).first()


@router.post("/auth/forgot")
def forgot(b: ForgotIn, bg: BackgroundTasks, db: Session = Depends(get_db)):
    """Always answers the same, whether the account exists or not (no way to find out who is registered)."""
    user = _find_by_identifier(db, b.identifier)
    code = None
    if user is not None:
        try:
            code = _issue_code(db, bg, user.email, "reset")
        except Exception as e:  # a 429 "wait" keeps the same answer
            if getattr(e, "status_code", None) != 429:
                raise
    return {"sent": True, "demo_code": _demo(code)}


@router.post("/auth/forgot/reset")
def forgot_reset(b: ResetIn, db: Session = Depends(get_db)):
    if not valid_password(b.new_password):
        raise err(400, "Password needs 8+ characters with letters and numbers.")
    user = _find_by_identifier(db, b.identifier)
    if user is None:
        raise err(400, "Wrong or expired code.")
    _check_code(db, user.email, "reset", b.code)
    user.password_hash = hash_password(b.new_password)  # also ends every remembered device
    for o in db.scalars(select(Otp).where(Otp.email == user.email, Otp.purpose == "reset")):
        db.delete(o)
    failed_logins.pop(user.username.lower(), None)
    add_log(db, f"Password reset: {user.username}")
    db.commit()
    return {"ok": True}
