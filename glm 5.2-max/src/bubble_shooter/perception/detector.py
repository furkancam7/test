"""Abstract detector interface."""
from abc import ABC, abstractmethod
from typing import List, Optional

from .types import Detection


class Detector(ABC):
    @abstractmethod
    def detect(self, frame: Optional[object], world=None) -> List[Detection]:
        """Return a list of Detection instances.

        `frame` is an HxWx3 uint8 RGB array (or None in sim-state mode).
        `world` is the live World (used by SimStateDetector).
        """
        ...