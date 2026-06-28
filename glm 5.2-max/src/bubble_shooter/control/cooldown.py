"""Simple monotonic cooldown timer."""


class Cooldown:
    def __init__(self, period: float):
        self.period = period
        self._t = 0.0

    def update(self, dt: float) -> None:
        self._t = max(0.0, self._t - dt)

    def can_fire(self) -> bool:
        return self._t <= 0.0

    def trigger(self) -> None:
        self._t = self.period

    @property
    def remaining(self) -> float:
        return self._t