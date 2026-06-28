from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class Cooldown:
    duration: float
    last_fire_time: float = -1_000_000.0

    def ready(self, now: float) -> bool:
        return now - self.last_fire_time >= self.duration

    def mark_fired(self, now: float) -> None:
        self.last_fire_time = now
