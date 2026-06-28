"""Shot cooldown — enforces a minimum delay between consecutive shots."""

from __future__ import annotations


class Cooldown:
    def __init__(self, seconds: float) -> None:
        self.seconds = max(0.0, seconds)
        self.last_shot_time: float | None = None

    def ready(self, now: float) -> bool:
        if self.last_shot_time is None:
            return True
        return (now - self.last_shot_time) >= self.seconds

    def trigger(self, now: float) -> None:
        self.last_shot_time = now

    def time_until_ready(self, now: float) -> float:
        if self.last_shot_time is None:
            return 0.0
        return max(0.0, self.seconds - (now - self.last_shot_time))
