from __future__ import annotations

from dataclasses import dataclass

from bubble_shooter.config.schema import DecisionConfig
from bubble_shooter.decision.scoring import ScoredTarget, score_detection
from bubble_shooter.perception.types import Detection


@dataclass(slots=True)
class TargetSelector:
    config: DecisionConfig
    screen_size: tuple[int, int]
    aim_speed: float

    def select(
        self, detections: list[Detection], crosshair: tuple[float, float]
    ) -> ScoredTarget | None:
        if not detections:
            return None
        scored = [
            score_detection(detection, crosshair, self.screen_size, self.aim_speed, self.config)
            for detection in detections
        ]
        return max(scored, key=lambda item: item.score)
