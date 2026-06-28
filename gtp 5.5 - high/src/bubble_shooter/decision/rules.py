from __future__ import annotations

from bubble_shooter.decision.scoring import ScoredTarget


def has_valid_target(target: ScoredTarget | None) -> bool:
    return target is not None and target.detection.confidence > 0.0 and target.score > -10.0
