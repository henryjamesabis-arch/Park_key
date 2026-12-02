"""Admin only: overview, approvals, spot requests, routes, queue control, deletes, log, ML retrain, report."""
from fastapi import APIRouter, Depends
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from .. import ml
from ..database import get_db, is_postgres
from ..deps import require_admin
from ..models import Log, QueueEntry, Route, Sample, Spot, User
from ..schemas import DriverRouteIn, RouteIn
from ..services import (active_entry, add_log, add_to_queue, end_entry, err, name_of, purge_route, purge_user,
                        queue_rows, route_name, serve_first, waiting)

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


def _count(db: Session, model, *conds) -> int:
    return db.scalar(select(func.count()).select_from(model).where(*conds)) or 0


def _driver(db: Session, driver_id: int) -> User:
    d = db.get(User, driver_id)
    if d is None or d.role != "driver":
        raise err(404, "Driver not found.")
    return d


def _drv_out(db: Session, d: User) -> dict:
    return {"id": d.id, "name": name_of(d), "username": d.username, "email": d.email, "status": d.status,
            "route_id": d.route_id, "route": route_name(db, d.route_id), "plate_number": d.plate_number}


@router.get("/overview")
def overview(db: Session = Depends(get_db)):
    return {
        "pending_applications": _count(db, User, User.role == "driver", User.status == "pending"),
        "pending_spots": _count(db, Spot, Spot.status == "pending"),
        "approved_drivers": _count(db, User, User.role == "driver", User.status == "active"),
        "drivers_in_queues": _count(db, QueueEntry, QueueEntry.status == "waiting"),
        "open_routes": _count(db, Route),
        "passengers": _count(db, User, User.role == "user"),
        "model": ml.info(),
    }


@router.get("/requests")
def requests_(db: Session = Depends(get_db)):
    apps = db.scalars(select(User).where(User.role == "driver", User.status == "pending").order_by(User.id))
    spots = []
    for s in db.scalars(select(Spot).where(Spot.status == "pending").order_by(Spot.id)):
        d = db.get(User, s.driver_id)
        spots.append({"id": s.id, "driver_id": s.driver_id, "driver_name": name_of(d), "plate_number": d.plate_number,
                      "route_id": s.route_id, "route": route_name(db, s.route_id)})
    return {"applications": [_drv_out(db, d) for d in apps], "spots": spots}


@router.get("/drivers")
def drivers(db: Session = Depends(get_db)):
    return [_drv_out(db, d) for d in db.scalars(select(User).where(User.role == "driver").order_by(User.id))]


@router.get("/passengers")
def passengers(db: Session = Depends(get_db)):
    return [{"id": u.id, "name": name_of(u), "username": u.username, "email": u.email,
             "favorite_route": route_name(db, u.favorite_route_id), "joined": u.created_at.isoformat()}
            for u in db.scalars(select(User).where(User.role == "user").order_by(User.id))]


def _change_status(db: Session, driver_id: int, status: str, msg: str, leave_queue: bool = False) -> dict:
    d = _driver(db, driver_id)
    d.status = status
    if leave_queue:
        e = active_entry(db, d.id)
        if e is not None:
            end_entry(db, e, "removed")
        for s in db.scalars(select(Spot).where(Spot.driver_id == d.id, Spot.status == "pending")):
            s.status = "declined"
    add_log(db, f"{msg} {name_of(d)}")
    db.commit()
    return {"ok": True}


@router.post("/drivers/{driver_id}/approve")
def approve(driver_id: int, db: Session = Depends(get_db)):
    return _change_status(db, driver_id, "active", "Approved driver")


@router.post("/drivers/{driver_id}/reject")
def reject(driver_id: int, db: Session = Depends(get_db)):
    return _change_status(db, driver_id, "rejected", "Rejected driver application:")


@router.post("/drivers/{driver_id}/suspend")
def suspend(driver_id: int, db: Session = Depends(get_db)):
    return _change_status(db, driver_id, "suspended", "Suspended driver", leave_queue=True)


@router.post("/drivers/{driver_id}/restore")
def restore(driver_id: int, db: Session = Depends(get_db)):
    return _change_status(db, driver_id, "active", "Restored driver")


@router.put("/drivers/{driver_id}/route")
def set_driver_route(driver_id: int, b: DriverRouteIn, db: Session = Depends(get_db)):
    d = _driver(db, driver_id)
    rt = db.get(Route, b.route_id) if b.route_id is not None else None
    if rt is None:
        raise err(404, "Route not found.")
    e = active_entry(db, d.id)
    if e is not None and e.route_id != rt.id:
        end_entry(db, e, "removed")
        db.flush()
        add_to_queue(db, d, rt)
    d.route_id = rt.id
    for s in db.scalars(select(Spot).where(Spot.driver_id == d.id, Spot.status == "pending")):
        s.route_id = rt.id
    add_log(db, f"{name_of(d)} moved to {rt.name}")
    db.commit()
    return {"ok": True}


def _pending_spot(db: Session, spot_id: int) -> Spot:
    s = db.get(Spot, spot_id)
    if s is None or s.status != "pending":
        raise err(404, "Request not found.")
    return s


@router.post("/spot-requests/{spot_id}/confirm")
def confirm_spot(spot_id: int, db: Session = Depends(get_db)):
    s = _pending_spot(db, spot_id)
    driver, rt = db.get(User, s.driver_id), db.get(Route, s.route_id)
    if active_entry(db, driver.id) is None:
        add_to_queue(db, driver, rt)
        add_log(db, f"Confirmed ₱10 and listed {name_of(driver)} on {rt.name}")
    s.status = "confirmed"
    db.commit()
    return {"ok": True}


@router.post("/spot-requests/{spot_id}/decline")
def decline_spot(spot_id: int, db: Session = Depends(get_db)):
    s = _pending_spot(db, spot_id)
    s.status = "declined"
    add_log(db, f"Declined spot request: {name_of(db.get(User, s.driver_id))}")
    db.commit()
    return {"ok": True}


@router.get("/routes")
def routes(db: Session = Depends(get_db)):
    return [{"id": r.id, "name": r.name, "is_open": r.is_open, "entries": queue_rows(db, r)}
            for r in db.scalars(select(Route).order_by(Route.id))]


@router.post("/routes")
def add_route(b: RouteIn, db: Session = Depends(get_db)):
    name = b.name.strip()
    if not name:
        raise err(400, "Route name is required.")
    if db.scalars(select(Route).where(func.lower(Route.name) == name.lower())).first():
        raise err(400, "That route already exists.")
    db.add(Route(name=name, is_open=True))
    add_log(db, f"Added route {name}")
    db.commit()
    return {"ok": True}


@router.post("/routes/{route_id}/next")
def call_next(route_id: int, db: Session = Depends(get_db)):
    rt = db.get(Route, route_id)
    if rt is None:
        raise err(404, "Route not found.")
    served = serve_first(db, rt)
    add_log(db, f"Driver left the queue: {name_of(db.get(User, served.driver_id))}")
    db.commit()
    return {"ok": True}


@router.delete("/queue/{entry_id}")
def remove_entry(entry_id: int, db: Session = Depends(get_db)):
    e = db.get(QueueEntry, entry_id)
    if e is None or e.status != "waiting":
        raise err(404, "Queue entry not found.")
    end_entry(db, e, "removed")
    add_log(db, f"Removed {name_of(db.get(User, e.driver_id))} from the queue")
    db.commit()
    return {"ok": True}


@router.delete("/drivers/{driver_id}")
def delete_driver(driver_id: int, db: Session = Depends(get_db)):
    d = _driver(db, driver_id)
    add_log(db, f"Deleted driver {name_of(d)}")
    purge_user(db, d)
    db.commit()
    return {"ok": True}


@router.delete("/passengers/{user_id}")
def delete_passenger(user_id: int, db: Session = Depends(get_db)):
    u = db.get(User, user_id)
    if u is None or u.role != "user":
        raise err(404, "Passenger not found.")
    add_log(db, f"Deleted passenger {name_of(u)}")
    purge_user(db, u)
    db.commit()
    return {"ok": True}


@router.delete("/routes/{route_id}")
def delete_route(route_id: int, db: Session = Depends(get_db)):
    rt = db.get(Route, route_id)
    if rt is None:
        raise err(404, "Route not found.")
    add_log(db, f"Deleted route {rt.name}")
    purge_route(db, rt)
    db.commit()
    return {"ok": True}


@router.get("/log")
def activity_log(db: Session = Depends(get_db)):
    rows = db.scalars(select(Log).order_by(Log.id.desc()).limit(60))
    return [{"text": x.text, "at": x.created_at.isoformat()} for x in rows]


@router.post("/ml/retrain")
def retrain(db: Session = Depends(get_db)):
    real = [{"route_id": s.route_id, "hour": s.hour, "dow": s.dow, "position": s.position, "wait_minutes": s.wait_minutes}
            for s in db.scalars(select(Sample))]
    meta = ml.train(real)
    add_log(db, f"Retrained wait-time model (MAE {meta['mae_minutes']} min, {meta['real_samples']} real samples)")
    db.commit()
    return meta


@router.get("/reports/routes")
def report_routes(db: Session = Depends(get_db)):
    """Reporting feature: drivers waiting + real average wait per route.
    On PostgreSQL this reads the SQL view v_route_summary (CTEs + LEFT JOINs, sql/02)."""
    if is_postgres():
        rows = db.execute(text("SELECT route_id, route, drivers_waiting, finished_trips, avg_wait_min "
                               "FROM v_route_summary ORDER BY route_id")).mappings().all()
        return [{**r, "avg_wait_min": float(r["avg_wait_min"]) if r["avg_wait_min"] is not None else None} for r in rows]
    out = []
    for r in db.scalars(select(Route).order_by(Route.id)):
        waits = [s.wait_minutes for s in db.scalars(select(Sample).where(Sample.route_id == r.id))]
        out.append({"route_id": r.id, "route": r.name, "drivers_waiting": len(waiting(db, r.id)),
                    "finished_trips": len(waits), "avg_wait_min": round(sum(waits) / len(waits), 1) if waits else None})
    return out
