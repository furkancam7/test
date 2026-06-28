from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from bubble_shooter.config.schema import SimulationConfig
from bubble_shooter.sim.entities import Bubble
from bubble_shooter.sim.physics import update_bubble
from bubble_shooter.utils.geometry import point_in_circle


@dataclass(slots=True)
class ShotResult:
    hit: bool
    bubble: Bubble | None
    error: float | None
    score_delta: int = 0


@dataclass(slots=True)
class World:
    width: int
    height: int
    config: SimulationConfig
    rng: random.Random = field(init=False)
    bubbles: list[Bubble] = field(default_factory=list)
    elapsed: float = 0.0
    score: int = 0
    _next_id: int = 1
    _spawn_accumulator: float = 0.0

    def __post_init__(self) -> None:
        self.rng = random.Random(self.config.seed)

    @property
    def active_bubbles(self) -> list[Bubble]:
        return [bubble for bubble in self.bubbles if bubble.alive]

    def update(self, dt: float) -> None:
        self.elapsed += dt
        self._spawn_accumulator += self.config.spawn_rate_per_sec * dt

        while self._spawn_accumulator >= 1.0:
            self._spawn_accumulator -= 1.0
            self.spawn_bubble()

        for bubble in self.bubbles:
            if not bubble.alive:
                continue
            update_bubble(bubble, dt, self.width, self.height, self.config.bounce)
            if bubble.age(self.elapsed) >= bubble.lifetime:
                bubble.alive = False

        self.bubbles = [bubble for bubble in self.bubbles if bubble.alive]

    def spawn_bubble(self) -> Bubble | None:
        if len(self.active_bubbles) >= self.config.max_active_bubbles:
            return None

        radius = self.rng.uniform(self.config.radius_min, self.config.radius_max)
        x = self.rng.uniform(radius, self.width - radius)
        y = self.rng.uniform(radius, self.height - radius)

        if not self.config.allow_overlap:
            for _ in range(20):
                candidate = (x, y)
                if all(
                    not point_in_circle(candidate, bubble.center, radius + bubble.radius + 4)
                    for bubble in self.active_bubbles
                ):
                    break
                x = self.rng.uniform(radius, self.width - radius)
                y = self.rng.uniform(radius, self.height - radius)

        speed = self.rng.uniform(self.config.speed_min, self.config.speed_max)
        angle = self.rng.uniform(0, math.tau)
        color = self.rng.choice(
            [
                (55, 180, 255),
                (255, 94, 126),
                (103, 232, 121),
                (254, 210, 85),
                (194, 125, 255),
            ]
        )
        bubble = Bubble(
            id=self._next_id,
            x=x,
            y=y,
            radius=radius,
            vx=math.cos(angle) * speed,
            vy=math.sin(angle) * speed,
            color=color,
            lifetime=self.rng.uniform(self.config.lifetime_min, self.config.lifetime_max),
            created_at=self.elapsed,
            score_value=max(1, int(radius)),
        )
        self._next_id += 1
        self.bubbles.append(bubble)
        return bubble

    def shoot(self, aim_position: tuple[float, float]) -> ShotResult:
        candidates = [
            bubble
            for bubble in self.active_bubbles
            if point_in_circle(aim_position, bubble.center, bubble.radius)
        ]
        if not candidates:
            return ShotResult(hit=False, bubble=None, error=None)

        bubble = min(
            candidates,
            key=lambda item: (aim_position[0] - item.x) ** 2 + (aim_position[1] - item.y) ** 2,
        )
        bubble.alive = False
        error = math.dist(aim_position, bubble.center)
        self.score += bubble.score_value
        return ShotResult(hit=True, bubble=bubble, error=error, score_delta=bubble.score_value)
