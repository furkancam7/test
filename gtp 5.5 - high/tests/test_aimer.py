from __future__ import annotations

from bubble_shooter.control.aimer import Aimer
from bubble_shooter.utils.geometry import distance


def test_smooth_aimer_converges_without_overshoot() -> None:
    aimer = Aimer(position=(0, 0), mode="smooth", max_speed=10)

    aimer.update((30, 0), 1.0)
    assert aimer.position == (10, 0)

    for _ in range(5):
        aimer.update((30, 0), 1.0)

    assert distance(aimer.position, (30, 0)) == 0
