from __future__ import annotations

import numpy as np

from bubble_shooter.perception.types import Detection
from bubble_shooter.sim.world import World


class SimStateDetector:
    def detect(self, frame: np.ndarray, world: World | None = None) -> list[Detection]:
        if world is None:
            raise ValueError("SimStateDetector requires a World instance.")

        detections: list[Detection] = []
        for bubble in world.active_bubbles:
            detections.append(
                Detection(
                    x=bubble.x,
                    y=bubble.y,
                    radius=bubble.radius,
                    confidence=1.0,
                    source_id=bubble.id,
                    vx=bubble.vx,
                    vy=bubble.vy,
                    lifetime=bubble.lifetime,
                    time_remaining=bubble.time_remaining(world.elapsed),
                )
            )
        return detections
