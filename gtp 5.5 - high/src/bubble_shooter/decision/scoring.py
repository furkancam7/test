from __future__ import annotations

from dataclasses import dataclass
from math import hypot

from bubble_shooter.config.schema import DecisionConfig
from bubble_shooter.perception.types import Detection
from bubble_shooter.utils.geometry import distance


@dataclass(slots=True)
class ScoredTarget:
    detection: Detection
    score: float
    distance: float
    estimated_aim_time: float


def score_detection(
    detection: Detection,
    crosshair: tuple[float, float],
    screen_size: tuple[int, int],
    aim_speed: float,
    config: DecisionConfig,
) -> ScoredTarget:
    dist = distance(crosshair, detection.center)
    diag = hypot(screen_size[0], screen_size[1])
    normalized_distance = dist / diag if diag else 0.0
    normalized_radius = min(1.0, detection.radius / config.max_expected_radius)
    estimated_aim_time = dist / max(aim_speed, 1.0)

    urgency = 0.0
    if detection.lifetime and detection.time_remaining is not None:
        urgency = 1.0 - max(0.0, min(1.0, detection.time_remaining / detection.lifetime))

    weights = config.weights
    score = (
        weights.radius * normalized_radius
        + weights.confidence * detection.confidence
        + weights.urgency * urgency
        - weights.distance * normalized_distance
        - weights.aim_time * estimated_aim_time
    )
    return ScoredTarget(detection, score, dist, estimated_aim_time)
