"""Adapter for the ``glm 5.2-max`` bot.

Reuses glm's own CV detector, decision (filter + score + select) and control
(aimer + cooldown). Only the world/spawn/physics is replaced by the shared
arena. The bot's hit resolution (``world.get_bubble_at``) is bypassed — the
arena is the judge — but glm's fire *discipline* (cooldown + alignment) is kept.

The bot's ``src`` directory must already be on ``sys.path`` before this module
is imported (``run_match.py`` does that).
"""

from __future__ import annotations

from bubble_shooter.config.schema import AppConfig
from bubble_shooter.control.aimer import Aimer
from bubble_shooter.control.cooldown import Cooldown
from bubble_shooter.decision.rules import filter_detections
from bubble_shooter.decision.target_selection import select_target
from bubble_shooter.perception.cv_detector import CVDetector

NAME = "glm 5.2-max"


class Agent:
    def __init__(self, width: int, height: int) -> None:
        cfg = AppConfig()
        cfg.detector.mode = "cv"
        # Normalisation in glm's scoring uses the sim size — match the arena.
        cfg.simulation.width = width
        cfg.simulation.height = height
        self.cfg = cfg
        self.detector = CVDetector(cfg)
        self.aimer = Aimer(cfg)
        self.cooldown = Cooldown(cfg.control.cooldown)
        # Exposed for the visual overlay: what the bot perceived this frame.
        self.detections: list[tuple[float, float, float]] = []
        self.target: tuple[float, float, float] | None = None

    def act(self, frame, dt: float) -> tuple[float, float, bool]:
        dets = self.detector.detect(frame)
        dets = filter_detections(dets, self.cfg)
        self.detections = [(d.x, d.y, d.radius) for d in dets]
        target, _ = select_target(
            dets, self.aimer.x, self.aimer.y, self.cfg, self.cfg.control.aim_speed
        )
        self.target = (target.x, target.y, target.radius) if target is not None else None
        self.cooldown.update(dt)
        fire = False
        if target is not None:
            self.aimer.update(target.x, target.y, dt)
            if self.cooldown.can_fire() and self.aimer.aligned_with(target.x, target.y):
                self.cooldown.trigger()
                fire = True
        return self.aimer.x, self.aimer.y, fire
