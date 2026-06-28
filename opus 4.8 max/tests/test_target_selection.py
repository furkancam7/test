"""Unit tests for scoring and rule-based target selection."""

from bubble_shooter.config.schema import AppConfig, RulesConfig, ScoringWeights
from bubble_shooter.decision.scoring import ScoreContext, score_detection
from bubble_shooter.decision.target_selection import TargetSelector
from bubble_shooter.perception.types import Detection

CENTER = (480.0, 360.0)  # default 960x720 window centre


def make_detection(cx, cy, radius=30.0, confidence=1.0, **kw):
    return Detection(cx=cx, cy=cy, radius=radius, confidence=confidence, **kw)


def test_closer_bubble_scores_higher_than_far():
    cfg = AppConfig()
    ctx = ScoreContext.from_config(cfg, crosshair=CENTER)
    near = make_detection(500.0, 360.0)
    far = make_detection(900.0, 700.0)
    assert score_detection(near, ctx).total > score_detection(far, ctx).total


def test_larger_bubble_scores_higher_when_equidistant():
    cfg = AppConfig()
    ctx = ScoreContext.from_config(cfg, crosshair=CENTER)
    big = make_detection(580.0, 360.0, radius=44.0)
    small = make_detection(380.0, 360.0, radius=14.0)  # same distance, smaller
    assert score_detection(big, ctx).total > score_detection(small, ctx).total


def test_selector_picks_best_target():
    selector = TargetSelector(AppConfig())
    near_big = make_detection(500.0, 360.0, radius=40.0, bubble_id=1)
    far_small = make_detection(900.0, 700.0, radius=12.0, bubble_id=2)
    target = selector.select([near_big, far_small], crosshair=CENTER)
    assert target is not None
    assert target.detection.bubble_id == 1


def test_selector_rejects_low_confidence():
    selector = TargetSelector(AppConfig())
    weak = [make_detection(500.0, 360.0, confidence=0.1, bubble_id=1)]
    assert selector.select(weak, crosshair=CENTER) is None


def test_selector_returns_none_for_empty():
    selector = TargetSelector(AppConfig())
    assert selector.select([], crosshair=CENTER) is None


def test_urgency_prioritises_expiring_bubble():
    # Same geometry and confidence; only the time-to-disappear differs.
    cfg = AppConfig()
    selector = TargetSelector(cfg)
    urgent = make_detection(380.0, 360.0, bubble_id=1, lifetime_remaining=0.4)
    relaxed = make_detection(580.0, 360.0, bubble_id=2, lifetime_remaining=6.5)
    target = selector.select([relaxed, urgent], crosshair=CENTER)
    assert target is not None
    assert target.detection.bubble_id == 1  # the urgent one wins


def test_unreachable_target_is_filtered():
    # A bubble that will expire long before the slow crosshair can arrive.
    cfg = AppConfig(
        aim={"mode": "smooth", "max_speed": 50.0, "align_tolerance": 10.0},
        rules=RulesConfig(require_reachable=True),
    )
    selector = TargetSelector(cfg)
    far_dying = make_detection(950.0, 700.0, bubble_id=1, lifetime_remaining=0.05)
    assert selector.select([far_dying], crosshair=CENTER) is None


def test_sticky_bonus_keeps_current_target():
    # detB is marginally better; a large sticky bonus should retain detA.
    cfg = AppConfig(rules=RulesConfig(sticky_bonus=5.0))
    selector = TargetSelector(cfg)
    det_a = make_detection(520.0, 360.0, radius=30.0, bubble_id=10)
    det_b = make_detection(510.0, 360.0, radius=31.0, bubble_id=20)  # slightly better
    # Without stickiness B would win:
    plain = TargetSelector(AppConfig())
    assert plain.select([det_a, det_b], crosshair=CENTER).detection.bubble_id == 20
    # With stickiness and A as the current target, A is retained:
    sticky = selector.select([det_a, det_b], crosshair=CENTER, current_target_key=10)
    assert sticky.detection.bubble_id == 10


def test_weights_change_outcome():
    # Cranking the radius weight to zero and distance weight high flips the choice.
    cfg = AppConfig(
        scoring=ScoringWeights(w_radius=0.0, w_distance=3.0, w_confidence=0.0, w_center=0.0)
    )
    ctx = ScoreContext.from_config(cfg, crosshair=CENTER)
    near_small = make_detection(490.0, 360.0, radius=12.0)
    far_big = make_detection(880.0, 700.0, radius=46.0)
    assert score_detection(near_small, ctx).total > score_detection(far_big, ctx).total
