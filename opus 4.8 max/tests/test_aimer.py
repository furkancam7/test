"""Unit tests for the aimer (instant / smooth / proportional)."""

import pytest

from bubble_shooter.config.schema import AimConfig
from bubble_shooter.control.aimer import Aimer
from bubble_shooter.utils.geometry import distance


def test_instant_jumps_to_target():
    aimer = Aimer(AimConfig(mode="instant"))
    assert aimer.update((0.0, 0.0), (123.0, -45.0), dt=1 / 60) == (123.0, -45.0)


def test_smooth_moves_at_capped_speed():
    aimer = Aimer(AimConfig(mode="smooth", max_speed=50.0))
    pos = aimer.update((0.0, 0.0), (1000.0, 0.0), dt=1.0)
    # max_speed * dt = 50 px in one second.
    assert pos == pytest.approx((50.0, 0.0))


def test_smooth_does_not_overshoot():
    aimer = Aimer(AimConfig(mode="smooth", max_speed=1000.0))
    pos = aimer.update((0.0, 0.0), (10.0, 0.0), dt=1.0)  # could move 1000px, target is 10
    assert pos == pytest.approx((10.0, 0.0))


def test_smooth_converges():
    aimer = Aimer(AimConfig(mode="smooth", max_speed=600.0, align_tolerance=5.0))
    pos = (0.0, 0.0)
    target = (300.0, 200.0)
    for _ in range(600):
        pos = aimer.update(pos, target, dt=1 / 60)
    assert distance(pos, target) <= 5.0


def test_proportional_converges_monotonically():
    aimer = Aimer(AimConfig(mode="proportional", kp=12.0, max_speed=1400.0, align_tolerance=8.0))
    pos = (0.0, 0.0)
    target = (300.0, -200.0)
    prev = distance(pos, target)
    for _ in range(600):
        pos = aimer.update(pos, target, dt=1 / 60)
        d = distance(pos, target)
        assert d <= prev + 1e-9  # never moves away from the target
        prev = d
    assert distance(pos, target) <= 8.0


def test_is_aligned_threshold():
    aimer = Aimer(AimConfig(align_tolerance=10.0))
    assert aimer.is_aligned((0.0, 0.0), (6.0, 0.0)) is True
    assert aimer.is_aligned((0.0, 0.0), (20.0, 0.0)) is False
