from __future__ import annotations

from math import hypot

Point = tuple[float, float]


def distance(a: Point, b: Point) -> float:
    return hypot(a[0] - b[0], a[1] - b[1])


def point_in_circle(point: Point, center: Point, radius: float) -> bool:
    return distance(point, center) <= radius


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def move_toward(current: Point, target: Point, max_distance: float) -> Point:
    dx = target[0] - current[0]
    dy = target[1] - current[1]
    dist = hypot(dx, dy)
    if dist == 0 or dist <= max_distance:
        return target
    scale = max_distance / dist
    return current[0] + dx * scale, current[1] + dy * scale
