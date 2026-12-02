"""Specialized feature: wait-time prediction (machine learning, scikit-learn).

Predicts the minutes until a driver is called, from queue position, rush hour, weekend and route.
Model   : Ridge regression  wait = position x (a + b*rush + c*weekend + d*route)
Data    : starts from synthetic "typical tricycle terminal" data so it works on day one; "Retrain"
          blends in REAL waits (rows of the `samples` table, written when an admin calls the next
          driver), weighted 5x so they gradually override the synthetic prior.
Time    : Philippine time (UTC+8).
"""
from datetime import datetime, timedelta, timezone
from typing import Any

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.model_selection import train_test_split

FALLBACK_MIN_PER_POSITION = 3.0
MANILA = timezone(timedelta(hours=8))

_model: Ridge | None = None
_meta: dict[str, Any] = {"trained": False}


def manila_now() -> datetime:
    return datetime.now(MANILA)


def info() -> dict[str, Any]:
    return dict(_meta)


def _feat(pos: int, hour: int, dow: int, route: int) -> list[float]:
    rush = 1.0 if (6 <= hour <= 8 or 16 <= hour <= 18) else 0.0
    weekend = 1.0 if dow >= 5 else 0.0
    return [float(pos), pos * rush, pos * weekend, float(pos * (route % 3))]


def _synthetic(n: int = 2500) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(42)
    xs, ys = [], []
    for _ in range(n):
        route = int(rng.integers(1, 8))
        hour = int(rng.integers(5, 23))
        dow = int(rng.integers(0, 7))
        qlen = int(rng.integers(1, 12))
        pos = int(rng.integers(0, qlen))
        rush = 1.0 if (6 <= hour <= 8 or 16 <= hour <= 18) else 0.0
        per_pos = 4.2 - 1.6 * rush - 0.4 * (1 if dow >= 5 else 0) + (route % 3) * 0.25  # busier = trikes leave faster
        xs.append(_feat(pos, hour, dow, route))
        ys.append(max(0.0, pos * per_pos + rng.normal() * 0.9))
    return np.array(xs), np.array(ys)


def train(real_samples: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Train (or retrain). `real_samples` = dicts with route_id, hour, dow, position, wait_minutes."""
    global _model, _meta
    real_samples = real_samples or []
    x, y = _synthetic()
    w = np.ones(len(y))
    if real_samples:
        rx = np.array([_feat(r["position"], r["hour"], r["dow"], r["route_id"]) for r in real_samples])
        ry = np.array([float(r["wait_minutes"]) for r in real_samples])
        x, y = np.vstack([x, rx]), np.concatenate([y, ry])
        w = np.concatenate([w, np.full(len(ry), 5.0)])
    xtr, xte, ytr, yte, wtr, _ = train_test_split(x, y, w, test_size=0.2, random_state=7)
    model = Ridge(alpha=1e-3, fit_intercept=False).fit(xtr, ytr, sample_weight=wtr)
    mae = float(np.mean(np.abs(model.predict(xte) - yte))) if len(yte) else 0.0
    _model = model
    _meta = {
        "trained": True,
        "mae_minutes": round(mae, 2),
        "samples": int(len(y) + len(real_samples) * 4),  # real rows count 5x
        "real_samples": len(real_samples),
    }
    return info()


def predict(position: int, queue_len: int, hour: int, dow: int, route_id: int) -> int:
    """Estimated minutes until called. `position` is 0-based (0 = next)."""
    if position <= 0:
        return 0
    if _model is None:
        return round(position * FALLBACK_MIN_PER_POSITION)
    y = float(_model.predict(np.array([_feat(position, hour, dow, route_id)]))[0])
    return max(1, round(y))


def demand_curve(route_id: int, dow: int) -> list[dict[str, int]]:
    """Predicted wait for a driver at position #4 in a 6-long queue, hour by hour."""
    return [{"hour": h, "wait": predict(3, 6, h, dow, route_id)} for h in range(5, 23)]
