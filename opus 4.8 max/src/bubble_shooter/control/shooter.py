"""Fire decision logic.

The shooter fires only when *all* of these hold:

* a valid target exists,
* the cooldown has elapsed, and
* the crosshair is aligned — either within ``align_tolerance`` of the (possibly
  led) aim point, or already physically inside the target bubble (which
  guarantees a ground-truth hit).

It returns a :class:`FireDecision` with a reason, which is handy for telemetry
and debugging why the agent is or isn't shooting.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..config.schema import AimConfig
from ..decision.target_selection import Target
from ..utils.geometry import Point, distance, point_in_circle


@dataclass
class FireDecision:
    fire: bool
    reason: str


class Shooter:
    def __init__(self, aim_cfg: AimConfig) -> None:
        self.tolerance = aim_cfg.align_tolerance

    def decide(
        self, crosshair: Point, target: Target | None, cooldown_ready: bool
    ) -> FireDecision:
        if target is None:
            return FireDecision(False, "no_target")
        if not cooldown_ready:
            return FireDecision(False, "cooldown")
        if not self._aligned(crosshair, target):
            return FireDecision(False, "not_aligned")
        return FireDecision(True, "fire")

    def _aligned(self, crosshair: Point, target: Target) -> bool:
        # Close enough to the predicted aim point ...
        if distance(crosshair, target.aim_point) <= self.tolerance:
            return True
        # ... or literally on top of the bubble right now (a sure hit).
        return point_in_circle(crosshair, target.center, target.radius * 0.9)
