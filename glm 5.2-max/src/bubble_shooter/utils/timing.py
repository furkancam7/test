"""Lightweight FPS / dt tracker."""
import time


class FPSCounter:
    def __init__(self):
        self.frames = 0
        self.last = time.perf_counter()
        self.fps = 0.0
        self._acc = 0.0

    def tick(self) -> float:
        now = time.perf_counter()
        dt = now - self.last
        self.last = now
        self._acc += dt
        self.frames += 1
        if self._acc >= 0.5:
            self.fps = self.frames / self._acc
            self.frames = 0
            self._acc = 0.0
        return dt