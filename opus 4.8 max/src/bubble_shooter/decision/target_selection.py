"""Rule-based target selection.

The selector never just "shoots the first detection". It filters detections
through the hard rules, scores the survivors, applies a small bonus for sticking
with the currently engaged target (anti-jitter), and returns the best one. It
also computes an ``aim_point`` that *leads* moving targets so the crosshair and
the bubble meet rather than chase.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..config.schema import AppConfig
from ..perception.types import Detection
from ..utils.geometry import Point, predict_position
from .rules import RuleContext, passes_hard_rules
from .scoring import ScoreBreakdown, ScoreContext, estimate_aim_time, score_detection

# Cap on how far ahead we extrapolate a moving target, in seconds. Keeps the
# lead sane when a detection's velocity estimate is briefly noisy.
_MAX_LEAD_TIME = 0.45


def detection_key(detection: Detection) -> int | None:
    """Stable identity for a detection across frames (sim id, else track id)."""
    if detection.bubble_id is not None:
        return detection.bubble_id
    return detection.track_id


@dataclass
class Target:
    """The chosen bubble plus the precomputed point the aimer should chase."""

    detection: Detection
    score: float
    breakdown: ScoreBreakdown
    aim_point: Point

    @property
    def center(self) -> Point:
        return self.detection.center

    @property
    def radius(self) -> float:
        return self.detection.radius

    @property
    def key(self) -> int | None:
        return detection_key(self.detection)


class TargetSelector:
    def __init__(self, cfg: AppConfig) -> None:
        self.cfg = cfg
        self._rules = cfg.rules
        self._aim = cfg.aim

    def select(
        self,
        detections: list[Detection],
        crosshair: Point,
        current_target_key: int | None = None,
    ) -> Target | None:
        """Pick the best admissible target, or ``None`` if there is none."""
        score_ctx = ScoreContext.from_config(self.cfg, crosshair)
        rule_ctx = RuleContext(
            crosshair=crosshair,
            aim_max_speed=self._aim.max_speed,
            instant_aim=self._aim.mode == "instant",
        )

        best: Target | None = None
        best_value = float("-inf")
        for det in detections:
            if not passes_hard_rules(det, self._rules, rule_ctx):
                continue
            breakdown = score_detection(det, score_ctx)
            value = breakdown.total
            if current_target_key is not None and detection_key(det) == current_target_key:
                value += self._rules.sticky_bonus
            if value > best_value:
                best_value = value
                aim_point = self._aim_point(det, crosshair)
                best = Target(
                    detection=det, score=value, breakdown=breakdown, aim_point=aim_point
                )
        return best

    def _aim_point(self, detection: Detection, crosshair: Point) -> Point:
        """Lead a moving target by its estimated aim time (if leading is on)."""
        if not self._aim.lead:
            return detection.center
        aim_time = estimate_aim_time(
            detection.center, crosshair, self._aim.max_speed, self._aim.mode == "instant"
        )
        lead_time = min(aim_time, _MAX_LEAD_TIME)
        if lead_time <= 0.0:
            return detection.center
        return predict_position(detection.center, detection.velocity, lead_time)
