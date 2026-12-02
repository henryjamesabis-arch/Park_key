"""Public data (landing page) and the live long-poll."""
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import live, ml
from ..database import get_db, ping
from ..models import Route, User
from ..services import name_of, waiting

router = APIRouter(tags=["public"])


@router.get("/health")
def health():
    return {"status": "ok", "database": "up" if ping() else "down", "model": ml.info()}


@router.get("/live/wait")
async def live_wait(since: int = -1):
    return {"v": await live.wait_for_change(since)}


@router.get("/public/live")
def public_live(db: Session = Depends(get_db)):
    total, routes = 0, []
    for rt in db.scalars(select(Route).where(Route.is_open.is_(True)).order_by(Route.id)):
        w = waiting(db, rt.id)
        total += len(w)
        routes.append({"name": rt.name, "count": len(w),
                       "drivers": [{"position": i + 1, "name": name_of(db.get(User, e.driver_id))}
                                   for i, e in enumerate(w[:3])]})
    return {"in_queue": total, "routes": routes}


@router.get("/public/routes")
def public_routes(db: Session = Depends(get_db)):
    return [{"id": r.id, "name": r.name} for r in db.scalars(select(Route).where(Route.is_open.is_(True)).order_by(Route.id))]
