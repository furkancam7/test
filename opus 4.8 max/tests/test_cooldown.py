"""Unit tests for the shot cooldown."""

import pytest

from bubble_shooter.control.cooldown import Cooldown


def test_ready_before_first_shot():
    cd = Cooldown(0.5)
    assert cd.ready(0.0) is True


def test_not_ready_until_interval_elapses():
    cd = Cooldown(0.5)
    cd.trigger(1.0)
    assert cd.ready(1.0) is False
    assert cd.ready(1.49) is False
    assert cd.ready(1.5) is True   # exactly at the boundary
    assert cd.ready(2.0) is True


def test_time_until_ready():
    cd = Cooldown(0.5)
    cd.trigger(1.0)
    assert cd.time_until_ready(1.2) == pytest.approx(0.3)
    assert cd.time_until_ready(1.5) == pytest.approx(0.0)
    assert cd.time_until_ready(5.0) == pytest.approx(0.0)


def test_zero_cooldown_always_ready():
    cd = Cooldown(0.0)
    cd.trigger(3.0)
    assert cd.ready(3.0) is True


def test_negative_cooldown_clamped_to_zero():
    cd = Cooldown(-2.0)
    assert cd.seconds == 0.0
