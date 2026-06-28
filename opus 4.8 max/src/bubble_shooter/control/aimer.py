"""Crosshair aiming with three selectable laws.

* ``instant``      — teleport the crosshair onto the aim point.
* ``smooth``       — move at a constant maximum speed toward the aim point.
* ``proportional`` — P-controller: speed proportional to the error, capped at
  ``max_speed``. Decelerates as it closes in.

All three are guaranteed not to overshoot, so repeated calls converge.
"""

from __future__ import annotations

from ..config.schema import AimConfig
from ..utils.geometry import (
    Point,
    add,
    distance,
    magnitude,
    move_towards,
    normalize,
    scale,
    sub,
)


class Aimer:
    def __init__(self, cfg: AimConfig) -> None:
        self.cfg = cfg

    def update(self, crosshair: Point, aim_point: Point, dt: float) -> Point:
        """Return the new crosshair position after one ``dt`` step."""
        mode = self.cfg.mode
        if mode == "instant":
            return aim_point
        if mode == "smooth":
            return move_towards(crosshair, aim_point, self.cfg.max_speed * dt)
        if mode == "proportional":
            return self._proportional(crosshair, aim_point, dt)
        raise ValueError(f"Unknown aim mode: {mode!r}")

    def _proportional(self, crosshair: Point, aim_point: Point, dt: float) -> Point:
        error = sub(aim_point, crosshair)
        dist = magnitude(error)
        if dist <= 1e-9:
            return aim_point
        speed = min(self.cfg.kp * dist, self.cfg.max_speed)
        step = min(speed * dt, dist)  # never overshoot
        return add(crosshair, scale(normalize(error), step))

    def is_aligned(
        self, crosshair: Point, aim_point: Point, tolerance: float | None = None
    ) -> bool:
        tol = self.cfg.align_tolerance if tolerance is None else tolerance
        return distance(crosshair, aim_point) <= tol

    def estimate_time(self, crosshair: Point, aim_point: Point) -> float:
        if self.cfg.mode == "instant" or self.cfg.max_speed <= 0.0:
            return 0.0
        return distance(crosshair, aim_point) / self.cfg.max_speed
