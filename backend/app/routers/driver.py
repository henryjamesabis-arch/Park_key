"""Driver: status, request a spot (admin confirms), leave the queue."""
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_driver
from ..models import Route, Spot, User
from ..services import active_entry, add_log, err, estimate, name_of, route_name, end_entry, waiting

router = APIRouter(prefix="/driver", tags=["driver"])


def _pending(db: Session, driver_id: int) -> list[Spot]:
    return list(db.scalars(select(Spot).where(Spot.driver_id == driver_id, Spot.status == "pending")))


@router.get("/status")
def status(u: User = Depends(require_driver), db: Session = Depends(get_db)):
    entry = active_entry(db, u.id)
    pending = (_pending(db, u.id) or [None])[0]
    queue = pending_out = None
    if entry is not None:
        rows = waiting(db, entry.route_id)
        pos0 = next(i for i, e in enumerate(rows) if e.id == entry.id)
        queue = {"route_id": entry.route_id, "route_name": route_name(db, entry.route_id), "position": pos0 + 1,
                 "est_wait_min": estimate(entry.route_id, pos0, len(rows)), "total": len(rows)}
    if pending is not None:
        pending_out = {"id": pending.id, "route_id": pending.route_id, "route_name": route_name(db, pending.route_id)}
    my_route = db.get(Route, u.route_id) if u.route_id else None
    return {"status": u.status, "route": {"id": my_route.id, "name": my_route.name} if my_route else None,
            "queue": queue, "pending_request": pending_out}


@router.post("/request-spot")
def request_spot(u: User = Depends(require_driver), db: Session = Depends(get_db)):
    if u.status != "active":
        raise err(403, "Your account is not approved yet.")
    rt = db.get(Route, u.route_id) if u.route_id else None
    if rt is None:
        raise err(400, "You have no route yet. Ask the admin to set your route.")
    if active_entry(db, u.id) is not None:
        raise err(400, "You are already in a queue.")
    if _pending(db, u.id):
        raise err(400, "You already have a pending request.")
    db.add(Spot(driver_id=u.id, route_id=rt.id, status="pending"))
    add_log(db, f"{name_of(u)} requested a spot on {rt.name}")
    db.commit()
    return {"ok": True}


@router.delete("/request-spot")
def cancel_request(u: User = Depends(require_driver), db: Session = Depends(get_db)):
    for s in _pending(db, u.id):
        s.status = "cancelled"
    db.commit()
    return {"ok": True}


@router.post("/leave")
def leave(u: User = Depends(require_driver), db: Session = Depends(get_db)):
    e = active_entry(db, u.id)
    if e is not None:
        end_entry(db, e, "left")
        add_log(db, f"{name_of(u)} left the queue")
    db.commit()
    return {"ok": True}
