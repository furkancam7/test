"""Unit tests for the geometry helpers."""

import math

import pytest

from bubble_shooter.utils.geometry import (
    clamp,
    distance,
    magnitude,
    move_towards,
    normalize,
    point_in_circle,
    predict_position,
)


def test_distance_axis_aligned():
    assert distance((0, 0), (3, 4)) == pytest.approx(5.0)


def test_clamp_bounds():
    assert clamp(5, 0, 10) == 5
    assert clamp(-1, 0, 10) == 0
    assert clamp(11, 0, 10) == 10
    # Reversed bounds are tolerated.
    assert clamp(5, 10, 0) == 5


def test_point_in_circle_inside_on_outside():
    center = (0.0, 0.0)
    assert point_in_circle((1.0, 1.0), center, 2.0) is True
    assert point_in_circle((2.0, 0.0), center, 2.0) is True  # exactly on the edge
    assert point_in_circle((3.0, 0.0), center, 2.0) is False


def test_move_towards_respects_max_delta():
    result = move_towards((0.0, 0.0), (10.0, 0.0), 3.0)
    assert result == pytest.approx((3.0, 0.0))


def test_move_towards_snaps_when_within_reach():
    # When the remaining distance is below max_delta the target is hit exactly.
    result = move_towards((0.0, 0.0), (10.0, 0.0), 100.0)
    assert result == pytest.approx((10.0, 0.0))


def test_move_towards_converges():
    pos = (0.0, 0.0)
    target = (37.0, -21.0)
    for _ in range(1000):
        pos = move_towards(pos, target, 1.0)
    assert distance(pos, target) == pytest.approx(0.0, abs=1e-6)


def test_normalize_unit_length_and_zero():
    nx, ny = normalize((0.0, 5.0))
    assert magnitude((nx, ny)) == pytest.approx(1.0)
    assert ny == pytest.approx(1.0)
    assert normalize((0.0, 0.0)) == (0.0, 0.0)


def test_predict_position_linear():
    assert predict_position((0.0, 0.0), (10.0, -5.0), 2.0) == pytest.approx((20.0, -10.0))


def test_magnitude_matches_hypot():
    assert magnitude((3.0, 4.0)) == pytest.approx(math.hypot(3.0, 4.0))
