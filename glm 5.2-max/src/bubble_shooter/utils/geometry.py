"""Pure geometric helpers."""
import math


def distance(x1: float, y1: float, x2: float, y2: float) -> float:
    return math.hypot(x2 - x1, y2 - y1)


def point_in_circle(px: float, py: float, cx: float, cy: float,
                    r: float, tolerance: float = 0.0) -> bool:
    return distance(px, py, cx, cy) <= r + tolerance


def angle_between(x1: float, y1: float, x2: float, y2: float) -> float:
    return math.atan2(y2 - y1, x2 - x1)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))