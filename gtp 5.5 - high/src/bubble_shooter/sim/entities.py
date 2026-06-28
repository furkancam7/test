from __future__ import annotations

from dataclasses import dataclass

Color = tuple[int, int, int]


@dataclass(slots=True)
class Bubble:
    id: int
    x: float
    y: float
    radius: float
    vx: float
    vy: float
    color: Color
    lifetime: float
    created_at: float
    score_value: int
    alive: bool = True

    @property
    def center(self) -> tuple[float, float]:
        return self.x, self.y

    def age(self, now: float) -> float:
        return max(0.0, now - self.created_at)

    def time_remaining(self, now: float) -> float:
        return max(0.0, self.lifetime - self.age(now))
