"""The simulation world: owns bubbles, spawns them, advances physics and
resolves shots against ground truth.

The world is the single source of truth. The ``sim`` detector reads it directly;
the ``cv`` detector only ever sees the *rendered* frame, never this object.
"""

from __future__ import annotations

import math
import random

from ..config.schema import AppConfig
from ..utils.geometry import Point, distance_sq, point_in_circle
from ..utils.timing import SimClock
from .entities import Bubble
from .physics import is_fully_off_screen, step_bubble

# Bright, well-separated colours that pop against the dark background. Picked so
# the classical CV detector has an easy time separating bubbles from the floor.
PALETTE: tuple[tuple[int, int, int], ...] = (
    (235, 64, 52),    # red
    (52, 211, 235),   # cyan
    (235, 201, 52),   # yellow
    (96, 235, 52),    # green
    (180, 96, 235),   # purple
    (235, 134, 52),   # orange
    (52, 134, 235),   # blue
    (235, 52, 168),   # magenta
)

_MAX_SPAWN_BACKLOG = 3.0
_MAX_PLACEMENT_TRIES = 12


class World:
    """Mutable container for all bubbles plus spawn / cull / shot logic."""

    def __init__(self, cfg: AppConfig, rng: random.Random, clock: SimClock) -> None:
        self.cfg = cfg
        self.rng = rng
        self.clock = clock
        self.bubbles: list[Bubble] = []

        self._next_id = 0
        self._spawn_accumulator = 0.0

        # Run-long counters used by the metrics layer.
        self.spawned_total = 0
        self.hit_total = 0
        self.escaped_total = 0

    # -- queries ---------------------------------------------------------
    @property
    def active_count(self) -> int:
        return sum(1 for b in self.bubbles if b.alive)

    def alive_bubbles(self) -> list[Bubble]:
        return [b for b in self.bubbles if b.alive]

    # -- per-frame update ------------------------------------------------
    def update(self, dt: float) -> None:
        """Spawn, integrate physics and remove dead/expired bubbles."""
        self._spawn_tick(dt)
        bounds = self.cfg.window.size
        for bubble in self.bubbles:
            if bubble.alive:
                step_bubble(bubble, dt, bounds, self.cfg.physics)
        self._cull(bounds)

    def _spawn_tick(self, dt: float) -> None:
        self._spawn_accumulator += self.cfg.spawn.rate * dt
        self._spawn_accumulator = min(self._spawn_accumulator, _MAX_SPAWN_BACKLOG)
        while self._spawn_accumulator >= 1.0:
            self._spawn_accumulator -= 1.0
            if self.active_count >= self.cfg.spawn.max_active:
                break
            self._spawn_one()

    def _cull(self, bounds: tuple[int, int]) -> None:
        survivors: list[Bubble] = []
        for bubble in self.bubbles:
            if not bubble.alive:
                # Already resolved this frame (shot). Counters handled at kill time.
                continue
            if bubble.age >= bubble.lifetime:
                bubble.kill(hit=False)
                self.escaped_total += 1
                continue
            if not self.cfg.physics.bounce and is_fully_off_screen(bubble, bounds):
                bubble.kill(hit=False)
                self.escaped_total += 1
                continue
            survivors.append(bubble)
        self.bubbles = survivors

    # -- spawning --------------------------------------------------------
    def _spawn_one(self) -> None:
        spawn = self.cfg.spawn
        phys = self.cfg.physics
        radius = self.rng.uniform(spawn.radius_min, spawn.radius_max)

        position = self._find_spawn_position(radius)
        if position is None:
            return  # could not place without overlap this tick; try again later
        x, y = position

        speed = self.rng.uniform(spawn.speed_min, spawn.speed_max)
        angle = self.rng.uniform(0.0, 2.0 * math.pi)
        lifetime = self.rng.uniform(spawn.lifetime_min, spawn.lifetime_max)
        score = self.rng.randint(spawn.score_min, spawn.score_max)
        color = self.rng.choice(PALETTE)
        grow = (
            self.rng.uniform(phys.grow_rate_min, phys.grow_rate_max)
            if phys.grow_shrink
            else 0.0
        )

        bubble = Bubble(
            id=self._next_id,
            x=x,
            y=y,
            vx=speed * math.cos(angle),
            vy=speed * math.sin(angle),
            radius=radius,
            base_radius=radius,
            color=color,
            lifetime=lifetime,
            score_value=score,
            grow_rate=grow,
            spawn_time=self.clock.now,
        )
        self._next_id += 1
        self.bubbles.append(bubble)
        self.spawned_total += 1

    def _find_spawn_position(self, radius: float) -> Point | None:
        width, height = self.cfg.window.size
        margin = radius + 2.0
        x_hi = max(margin, width - margin)
        y_hi = max(margin, height - margin)

        if self.cfg.noise.allow_overlap:
            return (self.rng.uniform(margin, x_hi), self.rng.uniform(margin, y_hi))

        for _ in range(_MAX_PLACEMENT_TRIES):
            x = self.rng.uniform(margin, x_hi)
            y = self.rng.uniform(margin, y_hi)
            if not self._overlaps_existing(x, y, radius):
                return (x, y)
        return None

    def _overlaps_existing(self, x: float, y: float, radius: float) -> bool:
        for bubble in self.bubbles:
            if not bubble.alive:
                continue
            min_dist = radius + bubble.radius
            if distance_sq((x, y), bubble.center) < min_dist * min_dist:
                return True
        return False

    # -- shooting --------------------------------------------------------
    def evaluate_shot(self, point: Point) -> Bubble | None:
        """Resolve a shot at ``point`` against ground truth.

        Returns the bubble that was hit (now killed) or ``None`` for a miss.
        When several bubbles overlap the point, the one whose centre is closest
        is taken — the most plausible "direct hit".
        """
        candidates = [
            b for b in self.bubbles if b.alive and point_in_circle(point, b.center, b.radius)
        ]
        if not candidates:
            return None
        target = min(candidates, key=lambda b: distance_sq(point, b.center))
        target.kill(hit=True)
        self.hit_total += 1
        return target
