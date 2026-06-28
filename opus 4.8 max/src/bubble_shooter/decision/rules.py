"""Hard admissibility rules applied *before* scoring.

Scoring decides which *admissible* target is best; these rules decide which
detections are admissible at all. Keeping them separate makes the policy easy to
read: a target must clear every rule here, then win on score.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..config.schema import RulesConfig
from ..perception.types import Detection
from ..utils.geometry import Point
from .scoring import estimate_aim_time


@dataclass
class RuleContext:
    crosshair: Point
    aim_max_speed: float
    instant_aim: bool


def passes_hard_rules(
    detection: Detection, rules: RulesConfig, ctx: RuleContext
) -> bool:
    """Return True if ``detection`` is a legal target."""
    if detection.confidence < rules.min_confidence:
        return False
    if detection.radius < rules.min_radius:
        return False
    if rules.require_reachable and detection.lifetime_remaining is not None:
        aim_time = estimate_aim_time(
            detection.center, ctx.crosshair, ctx.aim_max_speed, ctx.instant_aim
        )
        # Drop targets that will expire before the crosshair can reach them.
        if aim_time > detection.lifetime_remaining:
            return False
    return True
