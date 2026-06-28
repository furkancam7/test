from __future__ import annotations

import pygame

from bubble_shooter.config.schema import AppConfig
from bubble_shooter.control.aimer import Aimer
from bubble_shooter.control.cooldown import Cooldown
from bubble_shooter.control.shooter import Shooter
from bubble_shooter.decision.rules import has_valid_target
from bubble_shooter.decision.target_selection import TargetSelector
from bubble_shooter.perception.detector import create_detector
from bubble_shooter.sim.renderer import HudStats, Renderer
from bubble_shooter.sim.world import World
from bubble_shooter.telemetry.logger import TelemetryLogger
from bubble_shooter.telemetry.metrics import ShotEvent
from bubble_shooter.utils.geometry import distance
from bubble_shooter.utils.timing import FpsCounter


class BubbleShooterApp:
    def __init__(self, config: AppConfig, detector_mode: str = "sim") -> None:
        self.config = config
        self.detector_mode = detector_mode

    def run(self, max_seconds: float | None = None) -> TelemetryLogger:
        pygame.init()
        pygame.display.set_caption(self.config.window.title)
        surface = pygame.display.set_mode((self.config.window.width, self.config.window.height))
        clock = pygame.time.Clock()

        world = World(self.config.window.width, self.config.window.height, self.config.simulation)
        renderer = Renderer(surface, self.config.simulation)
        detector = create_detector(self.detector_mode, self.config.perception)
        selector = TargetSelector(
            config=self.config.decision,
            screen_size=(self.config.window.width, self.config.window.height),
            aim_speed=self.config.agent.max_aim_speed,
        )
        aimer = Aimer(
            position=self.config.agent.start_position,
            mode=self.config.agent.aim_mode,
            max_speed=self.config.agent.max_aim_speed,
            proportional_gain=self.config.agent.proportional_gain,
        )
        shooter = Shooter(
            Cooldown(self.config.agent.cooldown_sec), self.config.agent.fire_tolerance
        )
        telemetry = TelemetryLogger(self.config.telemetry.csv_path)
        fps_counter = FpsCounter()

        frame = renderer.render(world, aimer.position, HudStats())
        running = True
        while running:
            dt = clock.tick(self.config.window.fps) / 1000.0
            fps_counter.add(dt)
            telemetry.record_fps(fps_counter.average)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    running = False

            world.update(dt)
            detections = detector.detect(frame, world)
            selected = selector.select(detections, aimer.position)
            if not has_valid_target(selected):
                selected = None

            target_center = selected.detection.center if selected else None
            aim_position = aimer.update(target_center, dt)

            if shooter.should_fire(selected, aim_position, world.elapsed):
                shooter.mark_fired(world.elapsed)
                shot_result = world.shoot(aim_position)
                hit_bubble = shot_result.bubble
                reaction_time = None
                if hit_bubble is not None:
                    reaction_time = world.elapsed - hit_bubble.created_at
                target = selected.detection if selected else None
                error = shot_result.error
                if error is None and target is not None:
                    error = distance(aim_position, target.center)
                telemetry.record_shot(
                    ShotEvent(
                        timestamp=world.elapsed,
                        target_id=target.source_id if target else None,
                        aim_x=aim_position[0],
                        aim_y=aim_position[1],
                        target_x=target.x if target else None,
                        target_y=target.y if target else None,
                        hit=shot_result.hit,
                        distance_error=error,
                        selected_target_score=selected.score if selected else None,
                        active_bubble_count=len(world.active_bubbles),
                        reaction_time=reaction_time,
                    )
                )

            stats = HudStats(
                score=world.score,
                hits=telemetry.metrics.hits,
                misses=telemetry.metrics.misses,
                accuracy=telemetry.metrics.accuracy,
                avg_reaction_time=telemetry.metrics.average_reaction_time,
                fps=fps_counter.average,
            )
            frame = renderer.render(world, aim_position, stats, target_center)
            pygame.display.flip()

            if max_seconds is not None and world.elapsed >= max_seconds:
                running = False

        pygame.quit()
        print(telemetry.summary(world.score))
        return telemetry
