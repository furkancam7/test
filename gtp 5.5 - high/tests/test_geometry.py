from __future__ import annotations

from bubble_shooter.utils.geometry import distance, point_in_circle


def test_distance() -> None:
    assert distance((0, 0), (3, 4)) == 5


def test_point_in_circle() -> None:
    assert point_in_circle((3, 4), (0, 0), 5)
    assert not point_in_circle((6, 0), (0, 0), 5)
