"""World owns the bubble list and the spawn/update loop."""
import math
import itertools
import random

from ..config.schema import AppConfig
from .entities import Bubble
from .physics import step_bubble


class World:
    def __init__(self, config: AppConfig):
        self.config = config
        self.sim = config.simulation
        self.bc = config.bubble
        self.rng = random.Random(self.sim.seed)
        self._id_counter = itertools.count(1)
        self.bubbles: list[Bubble] = []
        self._spawn_accum = 0.0
        self.time = 0.0

    # -- spawning -----------------------------------------------------------
    def _random_bubble(self) -> Bubble:
        r = self.rng.uniform(*self.bc.radius_range)
        speed = self.rng.uniform(*self.bc.speed_range)
        angle = self.rng.uniform(0.0, 2 * math.pi)
        x = self.rng.uniform(r, self.sim.width - r)
        y = self.rng.uniform(r, self.sim.height - r)
        color = self.rng.choice(self.bc.colors)
        lifetime = self.rng.uniform(*self.bc.lifetime_range)
        return Bubble(
            id=next(self._id_counter),
            x=x, y=y, radius=r,
            vx=math.cos(angle) * speed,
            vy=math.sin(angle) * speed,
            color=color,
            lifetime=lifetime,
            score_value=self.bc.score_value,
        )

    def _can_spawn_at(self, x: float, y: float, r: float) -> bool:
        if self.bc.overlap_allowed:
            return True
        for b in self.bubbles:
            if (b.x - x) ** 2 + (b.y - y) ** 2 < (b.radius + r) ** 2:
                return False
        return True

    def _try_spawn(self) -> bool:
        for _ in range(10):
            b = self._random_bubble()
            if self._can_spawn_at(b.x, b.y, b.radius):
                self.bubbles.append(b)
                return True
        return False

    # -- update -------------------------------------------------------------
    def update(self, dt: float) -> None:
        self.time += dt
        self._spawn_accum += dt * self.bc.spawn_rate
        while self._spawn_accum >= 1.0:
            self._spawn_accum -= 1.0
            if len(self.bubbles) < self.bc.max_active:
                self._try_spawn()

        for b in self.bubbles:
            if self.bc.shrink_over_time and b.lifetime > 0:
                t = b.age / b.lifetime
                b.radius = max(4.0, b.initial_radius * (1.0 - 0.5 * t))
            step_bubble(b, dt, self.sim.width, self.sim.height, bounce=self.bc.bounce)

        self.bubbles = [b for b in self.bubbles if b.alive]

    # -- queries ------------------------------------------------------------
    def kill_bubble(self, bubble_id: int) -> bool:
        for b in self.bubbles:
            if b.id == bubble_id:
                b.alive = False
                return True
        return False

    def get_bubble_at(self, x: float, y: float, tolerance: float = 0.0):
        """Return the topmost (last drawn) bubble covering (x, y), or None."""
        for b in reversed(self.bubbles):
            if (b.x - x) ** 2 + (b.y - y) ** 2 <= (b.radius + tolerance) ** 2:
                return b
        return None