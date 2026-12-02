"""Park Keys API. Run:  uvicorn app.main:app --reload --port 8000   (interactive docs at /docs)"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select

from . import live, ml
from .config import settings
from .database import SessionLocal, init_db
from .models import Sample
from .routers import admin, auth, driver, passenger, public
from .seed import seed

if len(settings.SECRET_KEY) < 32:
    raise RuntimeError("SECRET_KEY must be at least 32 characters. Generate one: python -c \"import secrets; print(secrets.token_hex(32))\"")

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    with SessionLocal() as db:
        seed(db)
        real = [{"route_id": s.route_id, "hour": s.hour, "dow": s.dow, "position": s.position,
                 "wait_minutes": s.wait_minutes} for s in db.scalars(select(Sample))]
    ml.train(real)
    yield


app = FastAPI(title="Park Keys API", version="2.0.0",
              description="Community tricycle queue system. Flutter Web -> FastAPI -> PostgreSQL.", lifespan=lifespan)

app.add_middleware(CORSMiddleware, allow_origins=settings.cors_list, allow_methods=["*"], allow_headers=["*"],
                   allow_credentials=False, max_age=86400)


@app.middleware("http")
async def wake_live_screens(request: Request, call_next):
    """After every successful change wake all open screens (see live.py)."""
    response = await call_next(request)
    if request.method not in ("GET", "HEAD", "OPTIONS") and response.status_code < 400:
        p = request.url.path
        if not any(w in p for w in ("login", "send-code", "forgot")):
            live.bump()
    return response


@app.exception_handler(RequestValidationError)
async def validation_handler(_: Request, exc: RequestValidationError):
    """Same shape as every other error: {"detail": "message"}."""
    first = exc.errors()[0] if exc.errors() else {}
    return JSONResponse(status_code=422, content={"detail": f"Invalid request: {first.get('msg', 'check your entries')}."})


@app.exception_handler(Exception)
async def unexpected(_: Request, exc: Exception):
    logging.getLogger("parkkeys").exception("Unhandled error: %s", exc)
    return JSONResponse(status_code=500, content={"detail": "Server error. Please try again."})


for r in (public.router, auth.router, passenger.router, driver.router, admin.router):
    app.include_router(r)
