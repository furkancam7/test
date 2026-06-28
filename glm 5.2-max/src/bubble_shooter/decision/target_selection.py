"""Choose the best target by max score."""
from typing import List, Optional, Tuple

from ..perception.types import Detection
from .scoring import score_target


def select_target(dets: List[Detection], agent_x: float, agent_y: float,
                  config, aim_speed: float) -> Tuple[Optional[Detection], List[Tuple[Detection, float]]]:
    scored: List[Tuple[Detection, float]] = []
    for d in dets:
        s = score_target(d, agent_x, agent_y, config.decision,
                         config.simulation, aim_speed).score
        if s < config.decision.min_score:
            continue
        scored.append((d, s))
    if not scored:
        return None, []
    scored.sort(key=lambda t: t[1], reverse=True)
    return scored[0][0], scored