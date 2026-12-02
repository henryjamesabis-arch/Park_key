"""Queue / user helpers shared by the routers."""
from fastapi import HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from . import ml
from .database import is_postgres
from .models import Log, QueueEntry, Route, Sample, Spot, User, Otp, aware, utcnow
from .security import mask_email


def err(status: int, msg: str) -> HTTPException:
    return HTTPException(status_code=status, detail=msg)


def name_of(u: User) -> str:
    return " ".join(p for p in (u.first_name, u.middle_name, u.family_name) if p)


def route_name(db: Session, route_id: int | None) -> str | None:
    if route_id is None:
        return None
    r = db.get(Route, route_id)
    return r.name if r else None


def user_out(db: Session, u: User) -> dict:
    return {
        "id": u.id, "name": name_of(u), "first_name": u.first_name, "username": u.username,
        "email_masked": mask_email(u.email), "role": u.role, "status": u.status,
        "route": route_name(db, u.route_id), "plate_number": u.plate_number,
        "favorite_route_id": u.favorite_route_id, "favorite_route": route_name(db, u.favorite_route_id),
    }


def add_log(db: Session, text: str) -> None:
    db.add(Log(text=text))


def waiting(db: Session, route_id: int) -> list[QueueEntry]:
    return list(db.scalars(
        select(QueueEntry).where(QueueEntry.route_id == route_id, QueueEntry.status == "waiting").order_by(QueueEntry.id)
    ))


def active_entry(db: Session, driver_id: int) -> QueueEntry | None:
    return db.scalars(select(QueueEntry).where(QueueEntry.driver_id == driver_id, QueueEntry.status == "waiting")).first()


def estimate(route_id: int, pos0: int, qlen: int) -> int:
    t = ml.manila_now()
    return ml.predict(pos0, qlen, t.hour, t.weekday(), route_id)  # Python Monday=0


def queue_rows(db: Session, route: Route) -> list[dict]:
    entries = waiting(db, route.id)
    n = len(entries)
    out = []
    for i, e in enumerate(entries):
        d = db.get(User, e.driver_id)
        out.append({
            "entry_id": e.id, "driver_id": e.driver_id, "driver_name": name_of(d), "plate_number": d.plate_number,
            "position": i + 1, "est_wait_min": estimate(route.id, i, n),
        })
    return out


def add_to_queue(db: Session, driver: User, route: Route) -> None:
    n = len(waiting(db, route.id))
    db.add(QueueEntry(route_id=route.id, driver_id=driver.id, status="waiting",
                      position_at_join=n, queue_len_at_join=n + 1))
    driver.route_id = route.id


def end_entry(db: Session, e: QueueEntry, status: str) -> None:
    """Close a queue entry. A 'served' entry also becomes a training sample for the ML model."""
    e.status = status
    e.ended_at = utcnow()
    if status == "served":
        joined = aware(e.joined_at)
        minutes = max((e.ended_at - joined).total_seconds() / 60.0, 0.0)
        local = joined.astimezone(ml.MANILA)
        db.add(Sample(route_id=e.route_id, hour=local.hour, dow=local.weekday(), position=e.position_at_join,
                      queue_len=e.queue_len_at_join, wait_minutes=minutes))


def serve_first(db: Session, route: Route) -> QueueEntry:
    """Admin calls the next driver. On PostgreSQL the stored function fn_call_next does it
    (FOR UPDATE SKIP LOCKED: two admins can never serve the same driver)."""
    w = waiting(db, route.id)
    if not w:
        raise err(400, "Queue is empty.")
    first = w[0]
    if is_postgres():
        from sqlalchemy import text
        entry_id = db.execute(text("SELECT fn_call_next(:r)"), {"r": route.id}).scalar()
        served = db.get(QueueEntry, entry_id)
        db.refresh(served)
        return served
    end_entry(db, first, "served")
    return first


def purge_user(db: Session, u: User) -> None:
    """Delete a user and EVERYTHING that points at them (queue rows, spot requests, e-mail codes)."""
    for model in (QueueEntry, Spot):
        for row in db.scalars(select(model).where(model.driver_id == u.id)):
            db.delete(row)
    for row in db.scalars(select(Otp).where(Otp.email == u.email)):
        db.delete(row)
    db.flush()  # children first, then the parent
    db.delete(u)


def purge_route(db: Session, r: Route) -> None:
    """Delete a route and everything that belongs to it."""
    for model in (QueueEntry, Spot, Sample):
        for row in db.scalars(select(model).where(model.route_id == r.id)):
            db.delete(row)
    db.flush()
    db.execute(update(User).where(User.route_id == r.id).values(route_id=None))
    db.execute(update(User).where(User.favorite_route_id == r.id).values(favorite_route_id=None))
    db.delete(r)


def find_user_ci(db: Session, username: str) -> User | None:
    return db.scalars(select(User).where(func.lower(User.username) == username.lower())).first()
