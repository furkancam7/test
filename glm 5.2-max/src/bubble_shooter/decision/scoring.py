"""Rule-based scoring of a single detection as a potential target."""
import math
from dataclasses import dataclass

from ..perception.types import Detection


@dataclass
class ScoreBreakdown:
    score: float
    distance: float
    norm_distance: float
    norm_radius: float
    aim_time: float
    norm_aim: float
    urgency: float


def score_target(detection: Detection, agent_x: float, agent_y: float,
                 decision_cfg, sim_cfg, aim_speed: float) -> ScoreBreakdown:
    w = decision_cfg.weights

    diag = math.hypot(sim_cfg.width, sim_cfg.height)
    dist = math.hypot(detection.x - agent_x, detection.y - agent_y)
    norm_distance = min(1.0, dist / diag) if diag > 0 else 0.0

    norm_radius = min(1.0, detection.radius / 50.0)

    aim_time = dist / max(aim_speed, 1.0)
    norm_aim = min(1.0, aim_time / max(decision_cfg.max_aim_time, 1e-3))

    urgency = detection.urgency

    score = (
        w.w_radius * norm_radius
        + w.w_confidence * detection.confidence
        + w.w_urgency * urgency
        - w.w_distance * norm_distance
        - w.w_aim_time * norm_aim
    )
    return ScoreBreakdown(
        score=score,
        distance=dist,
        norm_distance=norm_distance,
        norm_radius=norm_radius,
        aim_time=aim_time,
        norm_aim=norm_aim,
        urgency=urgency,
    )