from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field


@dataclass(slots=True)
class FpsCounter:
    max_samples: int = 120
    samples: deque[float] = field(default_factory=deque)

    def add(self, dt: float) -> None:
        if dt > 0:
            self.samples.append(1.0 / dt)
        while len(self.samples) > self.max_samples:
            self.samples.popleft()

    @property
    def average(self) -> float:
        if not self.samples:
            return 0.0
        return sum(self.samples) / len(self.samples)
