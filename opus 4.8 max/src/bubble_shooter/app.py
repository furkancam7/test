"""Application wiring: the agent loop and the run driver.

``Agent`` bundles the four rule-based stages (perceive -> select -> aim -> decide
to fire) and owns the crosshair. ``App`` owns the world and ground-truth shot
resolution, advances the simulation with a fixed timestep, drives rendering and
records telemetry. The agent never touches the world directly — it only ever
sees ``Detection`` objects, which keeps perception swappable.
"""

from __future__ import annotations

import random
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .config.schema import AppConfig
from .control.aimer import Aimer
from .control.cooldown import Cooldown
from .control.shooter import FireDecision, Shooter
from .decision.target_selection import Target, TargetSelector
from .perception.detector import make_detector
from .perception.types import Detection
from .sim.world import World
from .telemetry.logger import ShotEvent, TelemetryLogger
from .telemetry.metrics import Metrics
from .telemetry.replay import ReplayRecorder
from .utils.geometry import Point, distance
from .utils.timing import FpsTracker, SimClock

# When running headless with no explicit frame budget, stop after this many
# frames so a "run forever" config still terminates in batch mode.
_HEADLESS_DEFAULT_FRAMES = 1800
_SHOT_FX_TTL = 6  # frames a hit/miss marker stays on screen


@dataclass
class AgentStep:
    """Everything the agent produced this frame (used for rendering + telemetry)."""

    detections: list[Detection]
    target: Target | None
    crosshair: Point
    fire: FireDecision


class Agent:
    """The autonomous rule-based player."""

    def __init__(self, cfg: AppConfig) -> None:
        self.cfg = cfg
        self.detector = make_detector(cfg)
        self.selector = TargetSelector(cfg)
        self.aimer = Aimer(cfg.aim)
        self.shooter = Shooter(cfg.aim)
        self.crosshair: Point = (cfg.window.width / 2.0, cfg.window.height / 2.0)
        self.current_target_key: int | None = None

    @property
    def needs_frame(self) -> bool:
        return self.detector.needs_frame

    def step(self, observation: Any, dt: float, cooldown_ready: bool) -> AgentStep:
        """Run one perceive -> select -> aim -> fire cycle."""
        detections = self.detector.detect(observation, dt)
        target = self.selector.select(detections, self.crosshair, self.current_target_key)
        self.current_target_key = target.key if target is not None else None

        # With no target the crosshair holds position (aim at itself => no move).
        aim_point = target.aim_point if target is not None else self.crosshair
        self.crosshair = self.aimer.update(self.crosshair, aim_point, dt)

        fire = self.shooter.decide(self.crosshair, target, cooldown_ready)
        return AgentStep(detections, target, self.crosshair, fire)


class App:
    """Owns the world, drives the loop, resolves shots, records telemetry."""

    def __init__(self, cfg: AppConfig) -> None:
        self.cfg = cfg
        self.headless = cfg.headless
        self.rng = random.Random(cfg.seed)
        self.clock = SimClock(cfg.dt)
        self.world = World(cfg, self.rng, self.clock)
        self.agent = Agent(cfg)
        self.metrics = Metrics()
        self.fps = FpsTracker()
        self.cooldown = Cooldown(cfg.shooter.cooldown)
        self.telemetry = TelemetryLogger(cfg.telemetry)
        self.replay = ReplayRecorder(cfg.telemetry)

        self.telemetry_path: Path | None = None
        self.replay_path: Path | None = None

        self._quit = False
        self._frame_count = 0
        self._shot_fx: tuple[Point, bool] | None = None
        self._shot_fx_ttl = 0

        # A renderer is needed for display *or* to feed the CV detector frames.
        self.renderer = None
        if (not self.headless) or self.agent.needs_frame:
            from .sim.renderer import Renderer

            self.renderer = Renderer(cfg, headless=self.headless)

        if cfg.max_frames > 0:
            self.max_frames = cfg.max_frames
        elif self.headless:
            self.max_frames = _HEADLESS_DEFAULT_FRAMES
        else:
            self.max_frames = 0  # unbounded; window close stops it

    # -- public driver ---------------------------------------------------
    def run(self) -> Metrics:
        try:
            while not self._should_stop():
                self._frame()
        finally:
            self.telemetry_path = self.telemetry.write_csv()
            self.replay_path = self.replay.save()
            if self.renderer is not None:
                self.renderer.close()
        return self.metrics

    def _should_stop(self) -> bool:
        if self._quit:
            return True
        return self.max_frames > 0 and self._frame_count >= self.max_frames

    # -- one frame -------------------------------------------------------
    def _frame(self) -> None:
        t0 = time.perf_counter()

        if self.renderer is not None and not self.headless and self.renderer.poll_quit():
            self._quit = True
            return

        now = self.clock.now
        observation = self._observation()
        cooldown_ready = self.cooldown.ready(now)
        step = self.agent.step(observation, self.cfg.dt, cooldown_ready)

        if step.fire.fire:
            self._resolve_shot(step, now)

        # Advance ground truth after the agent has acted on the current frame.
        self.world.update(self.cfg.dt)
        self.replay.record(self.clock.frame, now, self.world, step.crosshair)
        self.clock.tick()

        if self.renderer is not None and not self.headless:
            self._render(step)
            self.renderer.tick(self.cfg.window.fps)

        self.fps.update(time.perf_counter() - t0)
        self.metrics.record_fps(self.fps.fps)
        self._frame_count += 1

    def _observation(self) -> Any:
        if self.agent.needs_frame:
            assert self.renderer is not None
            return self.renderer.render_perception_frame(self.world)
        return self.world

    # -- shot resolution (ground truth) ---------------------------------
    def _resolve_shot(self, step: AgentStep, now: float) -> None:
        aim = step.crosshair
        target = step.target
        hit_bubble = self.world.evaluate_shot(aim)
        self.cooldown.trigger(now)
        hit = hit_bubble is not None

        if hit_bubble is not None:
            target_pos = hit_bubble.center
            distance_error = distance(aim, target_pos)
            target_id: int | None = hit_bubble.id
            score_gain = hit_bubble.score_value
            reaction_time: float | None = now - hit_bubble.spawn_time
        else:
            target_pos = target.center if target is not None else aim
            distance_error = distance(aim, target_pos) if target is not None else 0.0
            target_id = target.detection.bubble_id if target is not None else None
            score_gain = 0
            reaction_time = None

        event = ShotEvent(
            frame=self.clock.frame,
            timestamp=now,
            target_id=target_id,
            aim_x=aim[0],
            aim_y=aim[1],
            target_x=target_pos[0],
            target_y=target_pos[1],
            hit=hit,
            distance_error=distance_error,
            target_score=target.score if target is not None else 0.0,
            score_gain=score_gain,
            active_bubbles=self.world.active_count,
            reaction_time=reaction_time,
        )
        self.metrics.record_shot(event)
        self.telemetry.log_shot(event)
        self._shot_fx = (aim, hit)
        self._shot_fx_ttl = _SHOT_FX_TTL

    # -- rendering -------------------------------------------------------
    def _render(self, step: AgentStep) -> None:
        assert self.renderer is not None
        fx = self._shot_fx if self._shot_fx_ttl > 0 else None
        self.renderer.draw_scene(
            self.world,
            step.crosshair,
            self.metrics,
            target=step.target,
            detections=step.detections,
            shot_fx=fx,
        )
        self.renderer.present()
        if self._shot_fx_ttl > 0:
            self._shot_fx_ttl -= 1


def run_app(cfg: AppConfig) -> App:
    """Convenience: build, run and return the App (so callers can read paths)."""
    app = App(cfg)
    app.run()
    return app
