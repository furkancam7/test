from __future__ import annotations

from bubble_shooter.control.cooldown import Cooldown


def test_cooldown_ready_after_duration() -> None:
    cooldown = Cooldown(duration=0.5)
    assert cooldown.ready(0.0)

    cooldown.mark_fired(1.0)

    assert not cooldown.ready(1.2)
    assert cooldown.ready(1.5)
