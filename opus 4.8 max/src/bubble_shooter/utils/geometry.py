"""2D vector / geometry helpers used across perception, decision and control.

Everything is plain ``(x, y)`` tuples of floats so the helpers stay trivially
testable and free of any framework dependency.
"""

from __future__ import annotations

import math

Point = tuple[float, float]
Vec2 = tuple[float, float]


def clamp(value: float, lo: float, hi: float) -> float:
    """Clamp ``value`` to the inclusive ``[lo, hi]`` range."""
    if lo > hi:
        lo, hi = hi, lo
    return max(lo, min(hi, value))


def add(a: Point, b: Point) -> Point:
    return (a[0] + b[0], a[1] + b[1])


def sub(a: Point, b: Point) -> Vec2:
    """Vector pointing from ``b`` to ``a`` (``a - b``)."""
    return (a[0] - b[0], a[1] - b[1])


def scale(v: Vec2, s: float) -> Vec2:
    return (v[0] * s, v[1] * s)


def magnitude(v: Vec2) -> float:
    return math.hypot(v[0], v[1])


def distance(a: Point, b: Point) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def distance_sq(a: Point, b: Point) -> float:
    """Squared distance — cheaper when you only need to compare distances."""
    dx = a[0] - b[0]
    dy = a[1] - b[1]
    return dx * dx + dy * dy


def normalize(v: Vec2) -> Vec2:
    """Return a unit vector in the direction of ``v`` (``(0, 0)`` stays zero)."""
    mag = magnitude(v)
    if mag <= 1e-12:
        return (0.0, 0.0)
    return (v[0] / mag, v[1] / mag)


def point_in_circle(point: Point, center: Point, radius: float) -> bool:
    """True when ``point`` lies inside (or on) the circle ``(center, radius)``."""
    return distance_sq(point, center) <= radius * radius


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_point(a: Point, b: Point, t: float) -> Point:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t))


def move_towards(current: Point, target: Point, max_delta: float) -> Point:
    """Step ``current`` towards ``target`` by at most ``max_delta`` pixels.

    If the remaining distance is within ``max_delta`` the target is returned
    exactly, which guarantees convergence (no overshoot, no jitter).
    """
    if max_delta <= 0.0:
        return current
    delta = sub(target, current)
    dist = magnitude(delta)
    if dist <= max_delta or dist <= 1e-12:
        return target
    step = scale(delta, max_delta / dist)
    return add(current, step)


def predict_position(center: Point, velocity: Vec2, time_ahead: float) -> Point:
    """Linear extrapolation of a moving point ``time_ahead`` seconds into the future."""
    return (center[0] + velocity[0] * time_ahead, center[1] + velocity[1] * time_ahead)
