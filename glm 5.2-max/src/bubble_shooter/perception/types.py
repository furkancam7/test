"""Common detection type shared by all detector implementations."""
from dataclasses import dataclass


@dataclass
class Detection:
    x: float
    y: float
    radius: float
    confidence: float = 1.0
    vx: float = 0.0
    vy: float = 0.0
    source_id: int = -1
    color: tuple = (255, 255, 255)
    urgency: float = 0.5
    score_value: int = 100