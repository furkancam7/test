from __future__ import annotations

from bubble_shooter.config.schema import DecisionConfig, DecisionWeights
from bubble_shooter.decision.target_selection import TargetSelector
from bubble_shooter.perception.types import Detection


def test_target_selector_prefers_large_close_confident_target() -> None:
    config = DecisionConfig(
        max_expected_radius=50,
        weights=DecisionWeights(
            radius=0.8, confidence=0.4, urgency=0.0, distance=0.3, aim_time=0.1
        ),
    )
    selector = TargetSelector(config=config, screen_size=(800, 600), aim_speed=400)
    small_far = Detection(x=700, y=500, radius=10, confidence=0.8)
    large_close = Detection(x=120, y=100, radius=40, confidence=0.95)

    selected = selector.select([small_far, large_close], (100, 100))

    assert selected is not None
    assert selected.detection is large_close
