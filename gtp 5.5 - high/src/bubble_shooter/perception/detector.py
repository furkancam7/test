from __future__ import annotations

from bubble_shooter.config.schema import PerceptionConfig
from bubble_shooter.perception.cv_detector import CvBubbleDetector
from bubble_shooter.perception.sim_state_detector import SimStateDetector
from bubble_shooter.perception.types import Detector


def create_detector(mode: str, config: PerceptionConfig) -> Detector:
    normalized = mode.lower()
    if normalized in {"sim", "sim-state", "state"}:
        return SimStateDetector()
    if normalized in {"cv", "opencv"}:
        return CvBubbleDetector(config.cv)
    raise ValueError(f"Unknown detector mode '{mode}'. Expected 'sim' or 'cv'.")
