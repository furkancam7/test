from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from bubble_shooter.utils.geometry import distance, move_toward


@dataclass(slots=True)
class Aimer:
    position: tuple[float, float]
    mode: Literal["instant", "smooth", "proportional"] = "smooth"
    max_speed: float = 820.0
    proportional_gain: float = 8.0

    def update(self, target: tuple[float, float] | None, dt: float) -> tuple[float, float]:
        if target is None:
            return self.position
        if self.mode == "instant":
            self.position = target
        elif self.mode == "proportional":
            dist = distance(self.position, target)
            step = min(self.max_speed * dt, dist * self.proportional_gain * dt)
            self.position = move_toward(self.position, target, step)
        else:
            self.position = move_toward(self.position, target, self.max_speed * dt)
        return self.position
