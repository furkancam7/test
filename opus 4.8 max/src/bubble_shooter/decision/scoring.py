"""Target scoring.

A detection's desirability is a weighted sum of normalised factors:

    score =  w_radius     * normalized_radius
           + w_confidence * confidence
           + w_urgency    * urgency
           - w_distance   * normalized_distance
           - w_aim_time   * normalized_aim_time
           - w_center     * normalized_center_distance

All factors are normalised to ``[0, 1]`` so the weights (and only the weights)
control the trade-offs. Every weight is configurable from YAML.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..config.schema import AppConfig, ScoringWeights
from ..perception.types import Detection
from ..utils.geometry import Point, clamp, distance


@dataclass
class ScoreContext:
    """Pre-computed constants needed to score detections this frame."""

    crosshair: Point
    screen_center: Point
    diagonal: float
    radius_min: float
    radius_max: float
    urgency_horizon: float
    aim_max_speed: float
    instant_aim: bool
    weights: ScoringWeights

    @classmethod
    def from_config(cls, cfg: AppConfig, crosshair: Point) -> ScoreContext:
        w, h = cfg.window.size
        diagonal = (w * w + h * h) ** 0.5
        return cls(
            crosshair=crosshair,
            screen_center=(w / 2.0, h / 2.0),
            diagonal=diagonal,
            radius_min=cfg.spawn.radius_min,
            radius_max=cfg.spawn.radius_max,
            urgency_horizon=cfg.spawn.lifetime_max,
            aim_max_speed=cfg.aim.max_speed,
            instant_aim=cfg.aim.mode == "instant",
            weights=cfg.scoring,
        )


@dataclass
class ScoreBreakdown:
    """Signed, already-weighted contribution of every factor (sums to ``total``)."""

    radius_term: float
    confidence_term: float
    urgency_term: float
    distance_term: float
    aim_time_term: float
    center_term: float
    total: float


def normalized_radius(radius: float, radius_min: float, radius_max: float) -> float:
    if radius_max <= radius_min:
        return 1.0
    return clamp((radius - radius_min) / (radius_max - radius_min), 0.0, 1.0)


def urgency(detection: Detection, horizon: float) -> float:
    """1.0 when the bubble is about to vanish, 0.0 when freshly spawned.

    Returns 0.0 when the lifetime is unknown (e.g. the CV detector cannot see it).
    """
    if detection.lifetime_remaining is None or horizon <= 0.0:
        return 0.0
    return clamp(1.0 - detection.lifetime_remaining / horizon, 0.0, 1.0)


def estimate_aim_time(
    center: Point, crosshair: Point, aim_max_speed: float, instant: bool
) -> float:
    """Seconds needed to move the crosshair onto ``center``."""
    if instant or aim_max_speed <= 0.0:
        return 0.0
    return distance(center, crosshair) / aim_max_speed


def score_detection(detection: Detection, ctx: ScoreContext) -> ScoreBreakdown:
    """Compute the weighted score breakdown for one detection."""
    w = ctx.weights

    nr = normalized_radius(detection.radius, ctx.radius_min, ctx.radius_max)
    conf = clamp(detection.confidence, 0.0, 1.0)
    urg = urgency(detection, ctx.urgency_horizon)

    dist = distance(detection.center, ctx.crosshair)
    nd = clamp(dist / ctx.diagonal, 0.0, 1.0) if ctx.diagonal > 0 else 0.0

    aim_time = estimate_aim_time(
        detection.center, ctx.crosshair, ctx.aim_max_speed, ctx.instant_aim
    )
    aim_ref = ctx.diagonal / ctx.aim_max_speed if ctx.aim_max_speed > 0 else 1.0
    nat = clamp(aim_time / aim_ref, 0.0, 1.0) if aim_ref > 0 else 0.0

    center_dist = distance(detection.center, ctx.screen_center)
    half_diag = ctx.diagonal / 2.0
    nc = clamp(center_dist / half_diag, 0.0, 1.0) if half_diag > 0 else 0.0

    radius_term = w.w_radius * nr
    confidence_term = w.w_confidence * conf
    urgency_term = w.w_urgency * urg
    distance_term = -w.w_distance * nd
    aim_time_term = -w.w_aim_time * nat
    center_term = -w.w_center * nc

    total = (
        radius_term
        + confidence_term
        + urgency_term
        + distance_term
        + aim_time_term
        + center_term
    )
    return ScoreBreakdown(
        radius_term=radius_term,
        confidence_term=confidence_term,
        urgency_term=urgency_term,
        distance_term=distance_term,
        aim_time_term=aim_time_term,
        center_term=center_term,
        total=total,
    )
