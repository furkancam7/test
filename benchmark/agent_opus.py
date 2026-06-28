"""Adapter for the ``opus 4.8 max`` bot.

Reuses opus's CV detector (contour + circularity + tracker), its TargetSelector
(hard rules + scoring + target leading + sticky bonus), its Aimer and its
Cooldown. The arena replaces opus's World and is the judge of hits.

opus uses pydantic for config, so its AppConfig is built explicitly.
"""

from __future__ import annotations

from bubble_shooter.config.schema import AppConfig, DetectorConfig, WindowConfig
from bubble_shooter.control.aimer import Aimer
from bubble_shooter.control.cooldown import Cooldown
from bubble_shooter.decision.target_selection import TargetSelector
from bubble_shooter.perception.cv_detector import CVDetector

NAME = "opus 4.8 max"


class Agent:
    def __init__(self, width: int, height: int) -> None:
        cfg = AppConfig(
            window=WindowConfig(width=width, height=height),
            detector=DetectorConfig(mode="cv"),
        )
        self.cfg = cfg
        self.now = 0.0
        self.crosshair = (width / 2.0, height / 2.0)
        self._cur_key = None
        self.detector = CVDetector(cfg.detector.cv)
        self.selector = TargetSelector(cfg)
        self.aimer = Aimer(cfg.aim)
        self.cooldown = Cooldown(cfg.shooter.cooldown)
        # Exposed for the visual overlay: what the bot perceived this frame.
        self.detections: list[tuple[float, float, float]] = []
        self.target: tuple[float, float, float] | None = None

    def act(self, frame, dt: float) -> tuple[float, float, bool]:
        self.now += dt
        dets = self.detector.detect(frame, dt)
        self.detections = [(d.cx, d.cy, d.radius) for d in dets]
        target = self.selector.select(dets, self.crosshair, self._cur_key)
        if target is None:
            self._cur_key = None
            self.target = None
            return self.crosshair[0], self.crosshair[1], False
        self.target = (target.detection.cx, target.detection.cy, target.detection.radius)
        self._cur_key = target.key
        self.crosshair = self.aimer.update(self.crosshair, target.aim_point, dt)
        fire = self.cooldown.ready(self.now) and self.aimer.is_aligned(
            self.crosshair, target.aim_point
        )
        if fire:
            self.cooldown.trigger(self.now)
        return self.crosshair[0], self.crosshair[1], fire
