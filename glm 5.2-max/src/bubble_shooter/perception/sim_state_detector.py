"""Detector that reads exact bubble state from the World (oracle/debug mode)."""
from typing import List, Optional

from .detector import Detector
from .types import Detection


class SimStateDetector(Detector):
    def __init__(self, config):
        self.config = config

    def detect(self, frame: Optional[object] = None, world=None) -> List[Detection]:
        if world is None:
            return []
        out: List[Detection] = []
        for b in world.bubbles:
            out.append(Detection(
                x=b.x, y=b.y, radius=b.radius,
                confidence=1.0,
                vx=b.vx, vy=b.vy,
                source_id=b.id,
                color=b.color,
                urgency=b.urgency,
                score_value=b.score_value,
            ))
        return out