"""Core simulation entities."""
from dataclasses import dataclass


@dataclass
class Bubble:
    id: int
    x: float
    y: float
    radius: float
    vx: float
    vy: float
    color: tuple
    lifetime: float
    age: float = 0.0
    score_value: int = 100
    alive: bool = True
    initial_radius: float = 0.0
    initial_lifetime: float = 0.0

    def __post_init__(self):
        if self.initial_radius == 0.0:
            self.initial_radius = self.radius
        if self.initial_lifetime == 0.0:
            self.initial_lifetime = self.lifetime

    @property
    def remaining_lifetime(self) -> float:
        return max(0.0, self.lifetime - self.age)

    @property
    def urgency(self) -> float:
        """1.0 = about to disappear, 0.0 = just spawned."""
        if self.lifetime <= 0:
            return 1.0
        return 1.0 - (self.remaining_lifetime / self.lifetime)