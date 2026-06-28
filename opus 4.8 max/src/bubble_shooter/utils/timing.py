"""Time-keeping helpers.

``SimClock`` advances simulation time by a *fixed* ``dt`` per frame so the whole
simulation is deterministic and reproducible from a seed. ``FpsTracker`` measures
real wall-clock throughput for the on-screen FPS read-out (which is independent of
the fixed simulation step).
"""

from __future__ import annotations

from collections import deque


class SimClock:
    """Deterministic, fixed-step simulation clock."""

    def __init__(self, dt: float) -> None:
        if dt <= 0.0:
            raise ValueError("dt must be positive")
        self.dt = dt
        self.time = 0.0
        self.frame = 0

    def tick(self) -> float:
        """Advance one fixed step and return the new simulation time."""
        self.time += self.dt
        self.frame += 1
        return self.time

    @property
    def now(self) -> float:
        return self.time


class FpsTracker:
    """Rolling-average frames-per-second estimate from real frame durations."""

    def __init__(self, window: int = 60) -> None:
        self._durations: deque[float] = deque(maxlen=window)

    def update(self, frame_duration: float) -> None:
        if frame_duration > 0.0:
            self._durations.append(frame_duration)

    @property
    def fps(self) -> float:
        if not self._durations:
            return 0.0
        avg = sum(self._durations) / len(self._durations)
        return 1.0 / avg if avg > 0.0 else 0.0
