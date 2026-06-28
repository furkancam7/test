import math
from bubble_shooter.utils.geometry import distance, point_in_circle, clamp, lerp, angle_between


def test_distance_basic():
    assert distance(0, 0, 3, 4) == 5.0


def test_distance_zero():
    assert distance(1, 1, 1, 1) == 0.0


def test_point_in_circle_inside():
    assert point_in_circle(5, 5, 5, 5, 3)


def test_point_in_circle_outside():
    assert not point_in_circle(10, 10, 5, 5, 3)


def test_point_in_circle_with_tolerance():
    assert point_in_circle(8.5, 5, 5, 5, 3, tolerance=1.0)


def test_clamp():
    assert clamp(5, 0, 10) == 5
    assert clamp(-1, 0, 10) == 0
    assert clamp(11, 0, 10) == 10


def test_lerp():
    assert lerp(0, 10, 0.5) == 5


def test_angle_between():
    assert abs(angle_between(0, 0, 1, 0) - 0.0) < 1e-6
    assert abs(angle_between(0, 0, 0, 1) - math.pi / 2) < 1e-6