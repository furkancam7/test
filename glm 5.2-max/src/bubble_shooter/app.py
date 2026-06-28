"""Top-level orchestrator: ties sim, perception, decision, control, telemetry."""
import time

import pygame

from .config.schema import AppConfig
from .control.aimer import Aimer
from .control.shooter import Shooter
from .decision.rules import filter_detections
from .decision.target_selection import select_target
from .perception.cv_detector import CVDetector
from .perception.sim_state_detector import SimStateDetector
from .sim.renderer import Renderer
from .sim.world import World
from .telemetry.logger import TelemetryLogger
from .telemetry.metrics import Metrics
from .utils.timing import FPSCounter


class BubbleShooterApp:
    def __init__(self, config: AppConfig):
        pygame.init()
        self.config = config
        self.world = World(config)
        self.renderer = Renderer(config)
        if config.detector.mode == "cv":
            self.detector = CVDetector(config)
        else:
            self.detector = SimStateDetector(config)
        self.aimer = Aimer(config)
        self.shooter = Shooter(config)
        self.metrics = Metrics()
        self.logger = TelemetryLogger(config)
        self.fps = FPSCounter()
        self.running = False
        self._last_target_id = None
        self._target_acquire_time = None

    # -- main loop ----------------------------------------------------------
    def run(self) -> None:
        screen = pygame.display.set_mode(
            (self.config.simulation.width, self.config.simulation.height),
            pygame.SCALED, vsync=1,
        )
        pygame.display.set_caption("Rule-Based Bubble Shooter")
        self.renderer.init_font()
        clock = pygame.time.Clock()
        self.running = True
        start = time.perf_counter()

        while self.running:
            raw_dt = clock.tick(self.config.simulation.fps) / 1000.0
            dt = min(raw_dt, 1.0 / 30.0)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_q):
                    self.running = False

            # 1. World update
            self.world.update(dt)

            # 2. Render world (no crosshair) -> detection frame
            self.renderer.render_world(self.world)

            # 3. Perception
            if self.config.detector.mode == "cv":
                frame = self.renderer.to_rgb_array()
                dets = self.detector.detect(frame, self.world)
            else:
                dets = self.detector.detect(None, self.world)
            dets = filter_detections(dets, self.config)

            # 4. Decision
            target, _ = select_target(
                dets, self.aimer.x, self.aimer.y, self.config, self.config.control.aim_speed,
            )
            if target is not None and target.source_id != self._last_target_id:
                self._target_acquire_time = time.perf_counter()
                self._last_target_id = target.source_id

            # 5. Control: aim
            if target is not None:
                self.aimer.update(target.x, target.y, dt)

            # 6. Control: shoot
            self.shooter.update(dt)
            event = self.shooter.try_fire(target, self.aimer, self.world)
            if event is not None:
                if self._target_acquire_time is not None:
                    self.metrics.record_reaction(time.perf_counter() - self._target_acquire_time)
                    self._target_acquire_time = None
                self.logger.log(event, len(self.world.bubbles))
                self.metrics.record_shot(event)

            # 7. Telemetry / FPS
            self.metrics.record_frame(dt)
            self.fps.tick()

            # 8. Display
            screen.blit(self.renderer.surface, (0, 0))
            self.renderer.draw_overlay(screen, (self.aimer.x, self.aimer.y), self._build_hud())
            pygame.display.flip()

            if self.config.max_runtime > 0 and (time.perf_counter() - start) > self.config.max_runtime:
                self.running = False

        self.logger.close()
        if self.config.telemetry.print_summary:
            self._print_summary()
        pygame.quit()

    # -- helpers ------------------------------------------------------------
    def _build_hud(self) -> list[str]:
        m = self.metrics
        return [
            f"FPS: {self.fps.fps:5.1f}",
            f"Detector: {self.config.detector.mode.upper()}",
            f"Shots: {m.shots}  Hits: {m.hits}  Miss: {m.misses}",
            f"Accuracy: {m.accuracy * 100:5.1f}%",
            f"Score: {m.total_score}",
            f"Avg error: {m.avg_distance_error:5.1f}px",
            f"Avg reaction: {m.avg_reaction * 1000:5.1f}ms",
            f"Active bubbles: {len(self.world.bubbles)}",
        ]

    def _print_summary(self) -> None:
        s = self.metrics.summary()
        print("\n=== Simulation Summary ===")
        for k, v in s.items():
            if isinstance(v, float):
                print(f"  {k:20s}: {v:.3f}")
            else:
                print(f"  {k:20s}: {v}")