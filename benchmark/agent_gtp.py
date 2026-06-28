"""Adapter for the ``gtp 5.5 - high`` bot.

Reuses gtp's CV detector (HSV mask + contours + tracker), its TargetSelector,
its has_valid_target gate, its Aimer and its Shooter/Cooldown fire discipline.
The arena replaces gtp's World and is the judge of hits.
"""

from __future__ import annotations

from bubble_shooter.config.schema import AppConfig
from bubble_shooter.control.aimer import Aimer
from bubble_shooter.control.cooldown import Cooldown
from bubble_shooter.control.shooter import Shooter
from bubble_shooter.decision.rules import has_valid_target
from bubble_shooter.decision.target_selection import TargetSelector
from bubble_shooter.perception.cv_detector import CvBubbleDetector

NAME = "gtp 5.5 - high"


class Agent:
    def __init__(self, width: int, height: int) -> None:
        cfg = AppConfig()
        cfg.window.width = width
        cfg.window.height = height
        self.cfg = cfg
        self.now = 0.0
        self.detector = CvBubbleDetector(cfg.perception.cv)
        self.selector = TargetSelector(
            config=cfg.decision,
            screen_size=(width, height),
            aim_speed=cfg.agent.max_aim_speed,
        )
        self.aimer = Aimer(
            position=(width / 2.0, height / 2.0),
            mode=cfg.agent.aim_mode,
            max_speed=cfg.agent.max_aim_speed,
            proportional_gain=cfg.agent.proportional_gain,
        )
        self.shooter = Shooter(Cooldown(cfg.agent.cooldown_sec), cfg.agent.fire_tolerance)
        # Exposed for the visual overlay: what the bot perceived this frame.
        self.detections: list[tuple[float, float, float]] = []
        self.target: tuple[float, float, float] | None = None

    def act(self, frame, dt: float) -> tuple[float, float, bool]:
        self.now += dt
        dets = self.detector.detect(frame)
        self.detections = [(d.x, d.y, d.radius) for d in dets]
        selected = self.selector.select(dets, self.aimer.position)
        if not has_valid_target(selected):
            selected = None
        if selected is not None:
            d = selected.detection
            self.target = (d.x, d.y, d.radius)
        else:
            self.target = None
        target_center = selected.detection.center if selected else None
        aim = self.aimer.update(target_center, dt)
        fire = self.shooter.should_fire(selected, aim, self.now)
        if fire:
            self.shooter.mark_fired(self.now)
        return aim[0], aim[1], fire
