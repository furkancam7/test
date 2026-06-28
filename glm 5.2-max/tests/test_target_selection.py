from bubble_shooter.config.schema import AppConfig
from bubble_shooter.decision.target_selection import select_target
from bubble_shooter.perception.types import Detection


def test_prefers_larger_centred_target():
    cfg = AppConfig()
    cfg.simulation.width = 800
    cfg.simulation.height = 600
    dets = [
        Detection(x=400, y=300, radius=40, confidence=1.0),
        Detection(x=200, y=200, radius=10, confidence=1.0),
    ]
    target, scored = select_target(dets, 400, 300, cfg, cfg.control.aim_speed)
    assert target is not None
    assert target.radius == 40
    assert len(scored) == 2
    # Bigger, centred target must score higher than the smaller far one.
    assert scored[0][1] >= scored[1][1]


def test_returns_none_when_all_below_min_score():
    cfg = AppConfig()
    cfg.decision.min_score = 1_000.0
    dets = [Detection(x=400, y=300, radius=20, confidence=1.0)]
    target, scored = select_target(dets, 400, 300, cfg, cfg.control.aim_speed)
    assert target is None
    assert scored == []


def test_empty_input():
    cfg = AppConfig()
    target, scored = select_target([], 100, 100, cfg, cfg.control.aim_speed)
    assert target is None
    assert scored == []