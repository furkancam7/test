from bubble_shooter.config.schema import AppConfig
from bubble_shooter.control.aimer import Aimer


def test_instant_mode_jumps():
    cfg = AppConfig()
    cfg.control.aim_mode = "instant"
    a = Aimer(cfg)
    a.reset(0, 0)
    a.update(123.0, 456.0, 0.1)
    assert a.x == 123.0 and a.y == 456.0


def test_smooth_mode_converges():
    cfg = AppConfig()
    cfg.control.aim_mode = "smooth"
    cfg.control.aim_speed = 2000.0
    a = Aimer(cfg)
    a.reset(0, 0)
    for _ in range(2000):
        a.update(500.0, 500.0, 0.02)
        if abs(a.x - 500) < 0.5 and abs(a.y - 500) < 0.5:
            break
    assert abs(a.x - 500.0) < 1.0
    assert abs(a.y - 500.0) < 1.0


def test_smooth_mode_respects_max_speed():
    cfg = AppConfig()
    cfg.control.aim_mode = "smooth"
    cfg.control.aim_speed = 100.0   # px/s
    a = Aimer(cfg)
    a.reset(0, 0)
    a.update(1000.0, 0.0, 0.1)      # dt = 0.1s -> max step = 10px
    assert a.x <= 10.0 + 1e-6


def test_aligned_with_tolerance():
    cfg = AppConfig()
    cfg.control.tolerance = 5.0
    a = Aimer(cfg)
    a.reset(100, 100)
    assert a.aligned_with(103, 102)
    assert not a.aligned_with(200, 200)


def test_proportional_mode_stays_under_speed_cap():
    cfg = AppConfig()
    cfg.control.aim_mode = "proportional"
    cfg.control.proportional_gain = 50.0
    cfg.control.aim_speed = 500.0
    a = Aimer(cfg)
    a.reset(0, 0)
    a.update(1000.0, 0.0, 0.1)
    # Speed cap = 500 px/s * 0.1 s = 50 px max step in any direction
    assert a.x <= 50.0 + 1e-6