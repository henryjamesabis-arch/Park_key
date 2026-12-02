"""Tests run against a throw-away SQLite file (the ORM models create the tables).
The PostgreSQL-only parts (views, triggers, fn_call_next) are covered by sql/04..06 and docs/TESTING.md."""
import os
import tempfile

_dir = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_dir}/test.db"
os.environ["SECRET_KEY"] = "x" * 40
os.environ["DEMO_MODE"] = "true"
os.environ["BCRYPT_ROUNDS"] = "4"
os.environ["ADMIN_USERNAME"] = "admin"
os.environ["ADMIN_PASSWORD"] = "Admin12345"
os.environ["ADMIN_EMAIL"] = "admin@example.com"
os.environ["SMTP_USER"] = ""
os.environ["SMTP_PASS"] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def register(client, username, role="user", route_id=None, plate="ABC 1234"):
    email = f"{username}@example.com"
    code = client.post("/auth/send-code", json={"email": email}).json()["demo_code"]
    body = {"first_name": "Test", "family_name": "User", "username": username, "email": email,
            "password": "Passw0rd123", "role": role, "code": code, "accepted_privacy": True}
    if role == "driver":
        body.update(plate_number=plate, route_id=route_id)
    r = client.post("/auth/register", json=body)
    assert r.status_code == 200, r.text
    return r.json()


def login(client, username, password="Passw0rd123", remember=False):
    r = client.post("/auth/login", json={"username": username, "password": password, "remember_me": remember}).json()
    assert r["requires_code"] is True
    v = client.post("/auth/login/verify", json={"challenge": r["challenge"], "code": r["demo_code"], "remember_me": remember})
    assert v.status_code == 200, v.text
    return v.json()


@pytest.fixture(scope="session")
def admin_token(client):
    return login(client, "admin", "Admin12345")["access_token"]


@pytest.fixture(scope="session")
def first_route(client, admin_token):
    return client.get("/admin/routes", headers=auth(admin_token)).json()[0]["id"]
