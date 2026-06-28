from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import numpy as np

from bubble_shooter.sim.world import World


@dataclass(slots=True)
class Detection:
    x: float
    y: float
    radius: float
    confidence: float
    source_id: int | None = None
    vx: float | None = None
    vy: float | None = None
    lifetime: float | None = None
    time_remaining: float | None = None

    @property
    def center(self) -> tuple[float, float]:
        return self.x, self.y


class Detector(Protocol):
    def detect(self, frame: np.ndarray, world: World | None = None) -> list[Detection]: ...
