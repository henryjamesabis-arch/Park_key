"""Logged-in user: profile, favorite route, routes and live queues, ML demand curve."""
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import ml
from ..database import get_db
from ..deps import current_user
from ..models import Route, User
from ..schemas import FavoriteIn
from ..services import add_log, err, name_of, purge_user, queue_rows, user_out, waiting

router = APIRouter(tags=["user"])


@router.get("/me")
def me(u: User = Depends(current_user), db: Session = Depends(get_db)):
    return user_out(db, u)


@router.put("/me/favorite")
def set_favorite(b: FavoriteIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    if b.route_id is None:
        u.favorite_route_id = None
    else:
        rt = db.get(Route, b.route_id)
        if rt is None:
            raise err(404, "Route not found.")
        u.favorite_route_id = rt.id
    db.commit()
    return user_out(db, u)


@router.delete("/me")
def delete_me(u: User = Depends(current_user), db: Session = Depends(get_db)):
    if u.role == "admin":
        raise err(400, "The admin account cannot be deleted.")
    add_log(db, f"Account deleted: {name_of(u)}")
    purge_user(db, u)
    db.commit()
    return {"deleted": True}


@router.get("/routes")
def routes(_: User = Depends(current_user), db: Session = Depends(get_db)):
    out = []
    for rt in db.scalars(select(Route).order_by(Route.id)):
        w = waiting(db, rt.id)
        out.append({"id": rt.id, "name": rt.name, "is_open": rt.is_open, "count": len(w),
                    "next_driver": name_of(db.get(User, w[0].driver_id)) if w else None})
    return out


@router.get("/routes/{route_id}/queue")
def route_queue(route_id: int, _: User = Depends(current_user), db: Session = Depends(get_db)):
    rt = db.get(Route, route_id)
    if rt is None:
        raise err(404, "Route not found.")
    return {"route": {"id": rt.id, "name": rt.name, "is_open": rt.is_open}, "entries": queue_rows(db, rt)}


@router.get("/ml/demand/{route_id}")
def demand(route_id: int, _: User = Depends(current_user)):
    return {"model": ml.info(), "curve": ml.demand_curve(route_id, ml.manila_now().weekday())}
