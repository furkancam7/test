"""Simulation entities.

:class:`Bubble` is a plain mutable data holder. Motion / lifetime integration
lives in :mod:`bubble_shooter.sim.physics` so this module has no behaviour to
test beyond trivial derived properties.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..utils.geometry import Point, Vec2


@dataclass
class Bubble:
    """A single coloured bubble in the world."""

    id: int
    x: float
    y: float
    vx: float
    vy: float
    radius: float
    base_radius: float
    color: tuple[int, int, int]
    lifetime: float
    score_value: int = 10
    grow_rate: float = 0.0
    age: float = 0.0
    alive: bool = True
    was_hit: bool = False
    spawn_time: float = 0.0

    @property
    def center(self) -> Point:
        return (self.x, self.y)

    @property
    def velocity(self) -> Vec2:
        return (self.vx, self.vy)

    @property
    def remaining_lifetime(self) -> float:
        return max(0.0, self.lifetime - self.age)

    @property
    def life_fraction(self) -> float:
        """How much of the lifetime has elapsed, in ``[0, 1]``."""
        if self.lifetime <= 0.0:
            return 1.0
        return min(1.0, self.age / self.lifetime)

    def kill(self, *, hit: bool) -> None:
        """Mark this bubble as removed. ``hit`` distinguishes a shot from expiry."""
        self.alive = False
        self.was_hit = hit
