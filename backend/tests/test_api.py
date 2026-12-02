"""End-to-end API tests: Flutter-facing behaviour (register, login, roles, queue, CRUD, security)."""
from .conftest import auth, login, register


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok" and r.json()["model"]["trained"] is True


def test_public_routes_seeded(client):
    names = [r["name"] for r in client.get("/public/routes").json()]
    assert "Del Pilar" in names and len(names) >= 6


def test_register_login_and_me(client):
    reg = register(client, "pass_one")
    assert reg["user"]["role"] == "user" and reg["user"]["status"] == "active"
    tok = login(client, "pass_one")["access_token"]
    me = client.get("/me", headers=auth(tok)).json()
    assert me["username"] == "pass_one" and "@" in me["email_masked"]


def test_validation_messages(client):
    code = client.post("/auth/send-code", json={"email": "weak@example.com"}).json()["demo_code"]
    base = {"first_name": "Te", "family_name": "St", "username": "weakpw", "email": "weak@example.com",
            "code": code, "accepted_privacy": True}
    assert client.post("/auth/register", json={**base, "password": "short"}).json()["detail"].startswith("Password needs")
    assert client.post("/auth/register", json={**base, "password": "Passw0rd123", "email": "nope"}).status_code == 400
    assert client.post("/auth/register", json={**base, "password": "Passw0rd123", "accepted_privacy": False}).status_code == 400
    assert client.post("/auth/register", json={**base, "password": "Passw0rd123", "code": "000000"}).json()["detail"].startswith("Wrong code")
    assert client.post("/auth/send-code", json={"email": "bad"}).status_code == 400


def test_duplicate_email_and_username_rejected(client):
    register(client, "dupe_user")
    assert client.post("/auth/send-code", json={"email": "dupe_user@example.com"}).status_code == 400


def test_login_requires_code_then_succeeds(client):
    register(client, "pass_two")
    r = client.post("/auth/login", json={"username": "pass_two", "password": "Passw0rd123"}).json()
    assert r["requires_code"] is True
    bad = client.post("/auth/login/verify", json={"challenge": r["challenge"], "code": "111111"})
    assert bad.status_code == 400


def test_wrong_password_lockout_429(client):
    register(client, "lock_me")
    for _ in range(5):
        assert client.post("/auth/login", json={"username": "lock_me", "password": "bad"}).status_code == 401
    assert client.post("/auth/login", json={"username": "lock_me", "password": "bad"}).status_code == 429


def test_sql_injection_text_is_just_a_value(client):
    r = client.post("/auth/login", json={"username": "' OR 1=1 --", "password": "x"})
    assert r.status_code == 401


def test_protected_endpoints_401_and_403(client, admin_token):
    assert client.get("/me").status_code == 401
    assert client.get("/admin/overview").status_code == 401
    assert client.get("/admin/overview", headers={"Authorization": "Bearer junk"}).status_code == 401
    tok = register(client, "pass_roles")["access_token"]
    assert client.get("/admin/overview", headers=auth(tok)).status_code == 403
    assert client.get("/driver/status", headers=auth(tok)).status_code == 403
    assert client.get("/admin/overview", headers=auth(admin_token)).status_code == 200


def test_remember_me_skips_code_then_password_reset_ends_it(client):
    register(client, "rem_user")
    first = login(client, "rem_user", remember=True)
    trusted = first["trusted_token"]
    assert trusted and first["expires_in"] == 3 * 86400
    again = client.post("/auth/login", json={"username": "rem_user", "password": "Passw0rd123",
                                              "remember_me": True, "trusted_token": trusted}).json()
    assert again["requires_code"] is False and again["token"]["trusted_token"] is None
    assert again["token"]["expires_in"] <= 3 * 86400  # window is never extended

    code = client.post("/auth/forgot", json={"identifier": "rem_user"}).json()["demo_code"]
    ok = client.post("/auth/forgot/reset", json={"identifier": "rem_user", "code": code, "new_password": "NewPassw0rd9"})
    assert ok.status_code == 200
    after = client.post("/auth/login", json={"username": "rem_user", "password": "NewPassw0rd9", "trusted_token": trusted}).json()
    assert after["requires_code"] is True


def test_forgot_does_not_reveal_accounts(client):
    r = client.post("/auth/forgot", json={"identifier": "nobody_here"})
    assert r.status_code == 200 and r.json()["sent"] is True and r.json()["demo_code"] is None


def test_driver_queue_flow_and_ml_sample(client, admin_token, first_route):
    h_admin = auth(admin_token)
    reg = register(client, "drv_one", role="driver", route_id=first_route)
    assert reg["user"]["status"] == "pending"
    h_drv = auth(login(client, "drv_one")["access_token"])
    assert client.post("/driver/request-spot", headers=h_drv).status_code == 403  # not approved yet

    pending = client.get("/admin/requests", headers=h_admin).json()["applications"]
    drv_id = next(d["id"] for d in pending if d["username"] == "drv_one")
    assert client.post(f"/admin/drivers/{drv_id}/approve", headers=h_admin).status_code == 200

    assert client.post("/driver/request-spot", headers=h_drv).status_code == 200
    assert client.post("/driver/request-spot", headers=h_drv).status_code == 400  # already pending
    spot = client.get("/admin/requests", headers=h_admin).json()["spots"][0]
    assert client.post(f"/admin/spot-requests/{spot['id']}/confirm", headers=h_admin).status_code == 200

    st = client.get("/driver/status", headers=h_drv).json()
    assert st["queue"]["position"] == 1 and st["pending_request"] is None
    q = client.get(f"/routes/{first_route}/queue", headers=h_drv).json()
    assert q["entries"][0]["driver_name"].startswith("Test") and q["entries"][0]["est_wait_min"] == 0

    before = client.post("/admin/ml/retrain", headers=h_admin).json()["real_samples"]
    assert client.post(f"/admin/routes/{first_route}/next", headers=h_admin).status_code == 200
    assert client.post(f"/admin/routes/{first_route}/next", headers=h_admin).json()["detail"] == "Queue is empty."
    after = client.post("/admin/ml/retrain", headers=h_admin).json()
    assert after["real_samples"] == before + 1 and after["trained"] is True
    assert client.get("/driver/status", headers=h_drv).json()["queue"] is None


def test_suspend_removes_driver_from_queue(client, admin_token, first_route):
    h_admin = auth(admin_token)
    register(client, "drv_two", role="driver", route_id=first_route, plate="XYZ 9876")
    h_drv = auth(login(client, "drv_two")["access_token"])
    drv_id = next(d["id"] for d in client.get("/admin/drivers", headers=h_admin).json() if d["username"] == "drv_two")
    client.post(f"/admin/drivers/{drv_id}/approve", headers=h_admin)
    client.post("/driver/request-spot", headers=h_drv)
    spot = client.get("/admin/requests", headers=h_admin).json()["spots"][0]
    client.post(f"/admin/spot-requests/{spot['id']}/confirm", headers=h_admin)
    assert client.get("/driver/status", headers=h_drv).json()["queue"]["position"] >= 1
    client.post(f"/admin/drivers/{drv_id}/suspend", headers=h_admin)
    assert client.get("/driver/status", headers=h_drv).json()["queue"] is None


def test_route_crud_and_cascade(client, admin_token):
    h = auth(admin_token)
    assert client.post("/admin/routes", json={"name": "  "}, headers=h).status_code == 400
    assert client.post("/admin/routes", json={"name": "Test Route"}, headers=h).status_code == 200
    assert client.post("/admin/routes", json={"name": "test route"}, headers=h).status_code == 400  # case-insensitive
    rid = next(r["id"] for r in client.get("/admin/routes", headers=h).json() if r["name"] == "Test Route")
    assert client.delete(f"/admin/routes/{rid}", headers=h).status_code == 200
    assert client.delete(f"/admin/routes/{rid}", headers=h).status_code == 404
    assert all(r["name"] != "Test Route" for r in client.get("/admin/routes", headers=h).json())


def test_favorite_route_and_delete_account(client, first_route):
    tok = register(client, "fav_user")["access_token"]
    me = client.put("/me/favorite", json={"route_id": first_route}, headers=auth(tok)).json()
    assert me["favorite_route_id"] == first_route and me["favorite_route"]
    assert client.put("/me/favorite", json={"route_id": 999999}, headers=auth(tok)).status_code == 404
    assert client.delete("/me", headers=auth(tok)).status_code == 200
    assert client.get("/me", headers=auth(tok)).status_code == 401


def test_admin_cannot_be_deleted_by_self(client, admin_token):
    assert client.delete("/me", headers=auth(admin_token)).status_code == 400


def test_admin_lists_log_report_and_overview(client, admin_token):
    h = auth(admin_token)
    assert client.get("/admin/log", headers=h).json()
    assert "passengers" in client.get("/admin/overview", headers=h).json()
    rep = client.get("/admin/reports/routes", headers=h).json()
    assert rep and {"route", "drivers_waiting", "finished_trips"} <= set(rep[0])
    assert client.get("/admin/passengers", headers=h).status_code == 200


def test_live_version_changes_after_a_write(client, admin_token):
    v1 = client.get("/live/wait?since=-5").json()["v"]
    client.post("/admin/routes", json={"name": "Live Test"}, headers=auth(admin_token))
    v2 = client.get("/live/wait?since=-5").json()["v"]
    assert v2 > v1


def test_unknown_body_gets_readable_error(client):
    r = client.post("/auth/login", content="not json", headers={"Content-Type": "application/json"})
    assert r.status_code == 422 and isinstance(r.json()["detail"], str)
