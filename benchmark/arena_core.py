"""Shared, external arena for a *fair* comparison of the three bot folders.

The whole point of this module is fairness: it is the **single source of truth**
for the environment. Bubble spawning, physics, scoring, rendering and shot
resolution all live here and ONLY here. The three competing folders
(``glm 5.2-max``, ``gtp 5.5 - high``, ``opus 4.8 max``) never see this code and
cannot change it — they only receive a rendered RGB frame each tick and return
an action ``(aim_x, aim_y, fire)``.

Fairness guarantees:

* One fixed :class:`ArenaConfig` is used for every bot.
* The spawn schedule is **pre-generated** from the seed and is *independent of
  gameplay* — every bot faces the exact same bubbles appearing at the exact same
  times and places. Shooting a bubble never changes which bubbles spawn.
* Physics, the hit tolerance and the score awarded per bubble are arena-owned,
  so no bot can hand itself an easier world.

What stays with each bot (its "skill", legitimately judged): its CV detector,
its target-selection policy, its aiming law and its fire discipline
(cooldown / alignment tolerance / aim speed).
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

import numpy as np

try:
    import cv2
except ImportError as exc:  # pragma: no cover
    raise SystemExit("benchmark requires opencv-python (cv2). pip install opencv-python") from exc


# --------------------------------------------------------------------------- #
# Configuration — identical for every bot.
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class ArenaConfig:
    width: int = 960
    height: int = 720
    fps: int = 60

    spawn_rate: float = 1.6          # bubbles per second
    max_active: int = 10             # cap enforced at schedule-generation time
    radius_min: float = 16.0
    radius_max: float = 44.0
    speed_min: float = 40.0
    speed_max: float = 130.0
    lifetime_min: float = 4.0
    lifetime_max: float = 8.0
    bounce: bool = True

    hit_tolerance: float = 6.0       # px added to a bubble radius when resolving a shot
    background: tuple[int, int, int] = (12, 12, 20)

    seed: int = 42
    duration_s: float = 60.0

    # Bright, saturated colours so all three CV detectors (Hough / HSV / contour)
    # see crisp foreground blobs on the dark background.
    palette: tuple[tuple[int, int, int], ...] = (
        (235, 64, 52),    # red
        (52, 211, 235),   # cyan
        (235, 201, 52),   # yellow
        (96, 235, 52),    # green
        (180, 96, 235),   # purple
        (235, 134, 52),   # orange
        (52, 134, 235),   # blue
        (235, 52, 168),   # magenta
    )

    @property
    def dt(self) -> float:
        return 1.0 / float(self.fps)


def arena_config(difficulty: str = "normal", *, seconds: float = 60.0, seed: int = 42) -> "ArenaConfig":
    """Build a difficulty preset. All bots in a race share one of these."""
    if difficulty == "hard":
        # Many small, fast, short-lived bubbles on a compact board → no bot can
        # clear everything, so skill (perception + leading + aim) separates them.
        return ArenaConfig(
            width=600, height=480, fps=60,
            spawn_rate=3.2, max_active=18,
            radius_min=10.0, radius_max=26.0,
            speed_min=120.0, speed_max=320.0,
            lifetime_min=1.6, lifetime_max=3.2,
            bounce=True, hit_tolerance=4.0,
            seed=seed, duration_s=seconds,
        )
    if difficulty == "easy":
        return ArenaConfig(
            width=900, height=640,
            spawn_rate=0.9, max_active=6,
            radius_min=26.0, radius_max=46.0,
            speed_min=20.0, speed_max=60.0,
            lifetime_min=6.0, lifetime_max=10.0,
            seed=seed, duration_s=seconds,
        )
    return ArenaConfig(seed=seed, duration_s=seconds)


# --------------------------------------------------------------------------- #
# Entities.
# --------------------------------------------------------------------------- #
@dataclass
class Spawn:
    """A pre-scheduled bubble birth event (immutable plan)."""

    id: int
    t: float
    x: float
    y: float
    vx: float
    vy: float
    radius: float
    color: tuple[int, int, int]
    lifetime: float
    score_value: int


@dataclass
class Bubble:
    """A live bubble in the arena (mutable game state)."""

    id: int
    x: float
    y: float
    vx: float
    vy: float
    radius: float
    color: tuple[int, int, int]
    lifetime: float
    score_value: int
    age: float = 0.0
    alive: bool = True


def generate_spawns(cfg: ArenaConfig) -> list[Spawn]:
    """Deterministically pre-generate the entire bubble stream from the seed.

    The schedule does not depend on gameplay, so every bot faces an identical
    sequence. ``max_active`` is enforced here against *scheduled* occupancy
    (lifetime overlap), never against kills.
    """
    rng = random.Random(cfg.seed)
    spawns: list[Spawn] = []
    occupancy: list[tuple[float, float]] = []  # (spawn_t, end_t) of scheduled bubbles
    next_id = 0

    accum = 0.0
    steps = int(round(cfg.duration_s * cfg.fps))
    for step in range(steps):
        now = step * cfg.dt
        accum += cfg.spawn_rate * cfg.dt
        while accum >= 1.0:
            accum -= 1.0
            active = sum(1 for st, et in occupancy if st <= now < et)
            if active >= cfg.max_active:
                continue
            radius = rng.uniform(cfg.radius_min, cfg.radius_max)
            margin = radius + 2.0
            x = rng.uniform(margin, cfg.width - margin)
            y = rng.uniform(margin, cfg.height - margin)
            speed = rng.uniform(cfg.speed_min, cfg.speed_max)
            angle = rng.uniform(0.0, 2.0 * math.pi)
            lifetime = rng.uniform(cfg.lifetime_min, cfg.lifetime_max)
            color = rng.choice(cfg.palette)
            score = int(round(radius))
            spawns.append(
                Spawn(
                    id=next_id,
                    t=now,
                    x=x,
                    y=y,
                    vx=math.cos(angle) * speed,
                    vy=math.sin(angle) * speed,
                    radius=radius,
                    color=color,
                    lifetime=lifetime,
                    score_value=score,
                )
            )
            occupancy.append((now, now + lifetime))
            next_id += 1
    return spawns


# --------------------------------------------------------------------------- #
# Metrics.
# --------------------------------------------------------------------------- #
@dataclass
class Metrics:
    frames: int = 0
    shots: int = 0
    hits: int = 0
    misses: int = 0
    score: int = 0
    spawned: int = 0
    expired: int = 0          # bubbles that timed out without being shot
    sum_aim_error: float = 0.0  # distance from aim point to hit bubble centre

    @property
    def accuracy(self) -> float:
        return self.hits / self.shots if self.shots else 0.0

    @property
    def coverage(self) -> float:
        """Fraction of all spawned bubbles the bot managed to shoot."""
        return self.hits / self.spawned if self.spawned else 0.0

    @property
    def avg_aim_error(self) -> float:
        return self.sum_aim_error / self.hits if self.hits else 0.0

    def as_dict(self, bot: str) -> dict:
        return {
            "bot": bot,
            "frames": self.frames,
            "shots": self.shots,
            "hits": self.hits,
            "misses": self.misses,
            "accuracy": round(self.accuracy, 4),
            "score": self.score,
            "spawned": self.spawned,
            "expired": self.expired,
            "coverage": round(self.coverage, 4),
            "avg_aim_error": round(self.avg_aim_error, 3),
        }


# --------------------------------------------------------------------------- #
# Arena.
# --------------------------------------------------------------------------- #
class Arena:
    """Owns the world. Bots only ever touch :meth:`render` output and
    :meth:`resolve_shot`."""

    def __init__(self, cfg: ArenaConfig) -> None:
        self.cfg = cfg
        self.schedule = generate_spawns(cfg)
        self._spawn_cursor = 0
        self.time = 0.0
        self.bubbles: list[Bubble] = []
        self.metrics = Metrics()
        self.metrics.spawned = len(self.schedule)
        self._bg = np.array(cfg.background, dtype=np.uint8)

    # -- simulation ------------------------------------------------------
    def step(self, dt: float) -> None:
        """Activate due spawns, integrate physics, expire old bubbles."""
        self.time += dt
        self.metrics.frames += 1

        # Activate scheduled spawns whose time has arrived.
        while self._spawn_cursor < len(self.schedule) and self.schedule[self._spawn_cursor].t <= self.time:
            s = self.schedule[self._spawn_cursor]
            self._spawn_cursor += 1
            self.bubbles.append(
                Bubble(
                    id=s.id, x=s.x, y=s.y, vx=s.vx, vy=s.vy, radius=s.radius,
                    color=s.color, lifetime=s.lifetime, score_value=s.score_value,
                )
            )

        w, h = self.cfg.width, self.cfg.height
        for b in self.bubbles:
            if not b.alive:
                continue
            b.age += dt
            b.x += b.vx * dt
            b.y += b.vy * dt
            if self.cfg.bounce:
                if b.x < b.radius:
                    b.x = b.radius
                    b.vx = -b.vx
                elif b.x > w - b.radius:
                    b.x = w - b.radius
                    b.vx = -b.vx
                if b.y < b.radius:
                    b.y = b.radius
                    b.vy = -b.vy
                elif b.y > h - b.radius:
                    b.y = h - b.radius
                    b.vy = -b.vy

        survivors: list[Bubble] = []
        for b in self.bubbles:
            if not b.alive:
                continue
            if b.age >= b.lifetime:
                b.alive = False
                self.metrics.expired += 1
                continue
            survivors.append(b)
        self.bubbles = survivors

    @property
    def done(self) -> bool:
        return self.time >= self.cfg.duration_s and self._spawn_cursor >= len(self.schedule)

    # -- perception input (what the bot sees) ----------------------------
    def render(self) -> np.ndarray:
        """Return the current frame as an (H, W, 3) RGB uint8 array.

        This is the ONLY view a bot gets. Colours are written in RGB order so
        every detector's ``cvtColor(frame, RGB2*)`` call is correct.
        """
        frame = np.empty((self.cfg.height, self.cfg.width, 3), dtype=np.uint8)
        frame[:, :] = self._bg
        for b in self.bubbles:
            if not b.alive:
                continue
            cv2.circle(
                frame,
                (int(round(b.x)), int(round(b.y))),
                max(1, int(round(b.radius))),
                (int(b.color[0]), int(b.color[1]), int(b.color[2])),
                thickness=-1,
                lineType=cv2.LINE_AA,
            )
        return frame

    # -- action resolution (arena is the judge) --------------------------
    def resolve_shot(self, aim_x: float, aim_y: float) -> Bubble | None:
        """Resolve a fire action against ground truth.

        Finds the closest alive bubble whose centre is within
        ``radius + hit_tolerance`` of the aim point. Same rule for every bot.
        """
        self.metrics.shots += 1
        best: Bubble | None = None
        best_d2 = float("inf")
        for b in self.bubbles:
            if not b.alive:
                continue
            reach = b.radius + self.cfg.hit_tolerance
            d2 = (b.x - aim_x) ** 2 + (b.y - aim_y) ** 2
            if d2 <= reach * reach and d2 < best_d2:
                best_d2 = d2
                best = b
        if best is None:
            self.metrics.misses += 1
            return None
        best.alive = False
        self.metrics.hits += 1
        self.metrics.score += best.score_value
        self.metrics.sum_aim_error += math.sqrt(best_d2)
        return best
