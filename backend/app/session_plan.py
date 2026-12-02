"""Rules for "Remember me" in ONE place (pure Python, easy to test).

* Ticking "Remember me" and verifying the e-mail code starts a fixed window of `remember_days` days.
  Inside it the same device skips the code. The window is NOT extended by logging in again.
* A session never outlives the remembered window.
* Without "Remember me" the session lasts `normal_minutes` and the device is not remembered.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class SessionPlan:
    access_seconds: int  # <= 0 means: not allowed
    new_trust: bool      # True only when a NEW remembered-device window starts


def plan_session(*, code_verified: bool, remember_ticked: bool, now_sec: int, remember_days: int,
                 normal_minutes: int, trust_exp_sec: int | None = None) -> SessionPlan:
    wanted = remember_days * 86400 if remember_ticked else normal_minutes * 60
    if code_verified:
        return SessionPlan(wanted, remember_ticked)
    remaining = (trust_exp_sec or 0) - now_sec
    if remaining <= 0:
        return SessionPlan(0, False)
    return SessionPlan(min(wanted, remaining), False)
