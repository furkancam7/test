from __future__ import annotations

from dataclasses import dataclass

from bubble_shooter.control.cooldown import Cooldown
from bubble_shooter.decision.scoring import ScoredTarget
from bubble_shooter.utils.geometry import distance


@dataclass(slots=True)
class Shooter:
    cooldown: Cooldown
    fire_tolerance: float

    def should_fire(
        self, target: ScoredTarget | None, aim_position: tuple[float, float], now: float
    ) -> bool:
        if target is None or not self.cooldown.ready(now):
            return False
        return distance(aim_position, target.detection.center) <= self.fire_tolerance

    def mark_fired(self, now: float) -> None:
        self.cooldown.mark_fired(now)
