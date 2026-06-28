"""Ground-truth detector: reads exact bubble state straight from the world.

This bypasses computer vision entirely and is the reference used to validate the
decision and control layers in isolation — if the agent misbehaves with this
detector, the bug is *not* in perception.
"""

from __future__ import annotations

from typing import Any

from .detector import BaseDetector
from .types import Detection


class SimStateDetector(BaseDetector):
    name = "sim"
    needs_frame = False

    def detect(self, observation: Any, dt: float) -> list[Detection]:
        world = observation  # a sim.world.World
        return [
            Detection(
                cx=bubble.x,
                cy=bubble.y,
                radius=bubble.radius,
                confidence=1.0,
                vx=bubble.vx,
                vy=bubble.vy,
                bubble_id=bubble.id,
                lifetime_remaining=bubble.remaining_lifetime,
                score_value=bubble.score_value,
            )
            for bubble in world.alive_bubbles()
        ]
