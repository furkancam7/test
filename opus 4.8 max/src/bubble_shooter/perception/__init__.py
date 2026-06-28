"""Perception layer: turn a frame or sim-state into Detection objects."""

from .detector import BaseDetector, make_detector
from .types import Detection

__all__ = ["BaseDetector", "Detection", "make_detector"]
