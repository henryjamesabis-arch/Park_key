"""API smoke test against a RUNNING server (needs DEMO_MODE=true so codes come back in the response).

    python tools/smoke_test.py                      # http://127.0.0.1:8000, admin / Admin12345
    ADMIN_PASS=... python tools/smoke_test.py https://your-api.example.com
Uses only the standard library.
"""
import json
import os
import sys
import urllib.error
import urllib.request

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
ADMIN = os.environ.get("ADMIN_USER", "admin"), os.environ.get("ADMIN_PASS", "Admin12345")
failed = 0


def call(method, path, body=None, token=None):
    req = urllib.request.Request(BASE + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {token}"} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read() or "null")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or "null")


def check(name, cond):
    global failed
    print(("PASS " if cond else "FAIL ") + name)
    failed += 0 if cond else 1


def login(u, p):
    _, r = call("POST", "/auth/login", {"username": u, "password": p})
    _, v = call("POST", "/auth/login/verify", {"challenge": r["challenge"], "code": r["demo_code"]})
    return v["access_token"]


s, h = call("GET", "/health")
check("health + database up + model trained", s == 200 and h["database"] == "up" and h["model"]["trained"])
s, _ = call("GET", "/me")
check("no token -> 401", s == 401)
adm = login(*ADMIN)
check("admin login with e-mail code", bool(adm))
suffix = os.urandom(3).hex()
user, email = f"smoke_{suffix}", f"smoke_{suffix}@example.com"
_, c = call("POST", "/auth/send-code", {"email": email})
check("demo_code present (DEMO_MODE=true)", bool(c.get("demo_code")))
s, _ = call("POST", "/auth/register", {"first_name": "Smoke", "family_name": "Test", "username": user, "email": email,
                                       "password": "weak", "code": c["demo_code"], "accepted_privacy": True})
check("weak password rejected (400)", s == 400)
s, reg = call("POST", "/auth/register", {"first_name": "Smoke", "family_name": "Test", "username": user, "email": email,
                                         "password": "Passw0rd123", "code": c["demo_code"], "accepted_privacy": True})
check("register passenger (CREATE)", s == 200)
tok = reg["access_token"]
s, me = call("GET", "/me", token=tok)
check("read profile (READ)", s == 200 and me["username"] == user)
s, routes = call("GET", "/routes", token=tok)
rid = routes[0]["id"]
s, me = call("PUT", "/me/favorite", {"route_id": rid}, tok)
check("update favorite route (UPDATE)", s == 200 and me["favorite_route_id"] == rid)
s, _ = call("GET", "/admin/overview", token=tok)
check("passenger on admin endpoint -> 403", s == 403)
s, _ = call("POST", "/admin/routes", {"name": f"Smoke {suffix}"}, adm)
check("admin adds route (CREATE)", s == 200)
_, ar = call("GET", "/admin/routes", token=adm)
new = next(r for r in ar if r["name"] == f"Smoke {suffix}")
s, _ = call("DELETE", f"/admin/routes/{new['id']}", token=adm)
check("admin deletes route (DELETE)", s == 200)
s, _ = call("DELETE", "/me", token=tok)
check("passenger deletes own account (DELETE)", s == 200)
s, _ = call("GET", "/me", token=tok)
check("deleted account's token no longer works", s == 401)
s, rep = call("GET", "/admin/reports/routes", token=adm)
check("report endpoint", s == 200 and isinstance(rep, list))
s, _ = call("POST", "/auth/login", {"username": "' OR 1=1 --", "password": "x"})
check("SQL-injection text -> plain 401", s == 401)
print("\nALL CHECKS PASSED" if not failed else f"\n{failed} CHECK(S) FAILED")
sys.exit(1 if failed else 0)
