"""Detector interface and factory.

Both detectors expose the same ``detect(observation, dt) -> list[Detection]``
contract so they are fully swappable. They differ only in what ``observation``
is: the sim detector reads a :class:`~bubble_shooter.sim.world.World`, the CV
detector reads a rendered RGB frame (``numpy.ndarray``). ``needs_frame`` tells
the app which one to hand over.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from ..config.schema import AppConfig
from .types import Detection


class BaseDetector(ABC):
    """Common detector contract."""

    #: Human-readable mode name ("sim" or "cv").
    name: str = "base"
    #: When True the app must pass a rendered RGB frame, not the World object.
    needs_frame: bool = False

    @abstractmethod
    def detect(self, observation: Any, dt: float) -> list[Detection]:
        """Return the bubbles visible in ``observation``."""
        raise NotImplementedError


def make_detector(cfg: AppConfig) -> BaseDetector:
    """Instantiate the detector selected by ``cfg.detector.mode``."""
    mode = cfg.detector.mode
    if mode == "sim":
        from .sim_state_detector import SimStateDetector

        return SimStateDetector()
    if mode == "cv":
        from .cv_detector import CVDetector

        return CVDetector(cfg.detector.cv)
    raise ValueError(f"Unknown detector mode: {mode!r}")
