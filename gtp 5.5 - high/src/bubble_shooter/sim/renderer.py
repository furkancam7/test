from __future__ import annotations

import random
from dataclasses import dataclass

import numpy as np
import pygame

from bubble_shooter.config.schema import SimulationConfig
from bubble_shooter.sim.world import World


@dataclass(slots=True)
class HudStats:
    score: int = 0
    hits: int = 0
    misses: int = 0
    accuracy: float = 0.0
    avg_reaction_time: float = 0.0
    fps: float = 0.0


class Renderer:
    def __init__(self, surface: pygame.Surface, config: SimulationConfig) -> None:
        self.surface = surface
        self.config = config
        self.font = pygame.font.Font(None, 24)
        self.small_font = pygame.font.Font(None, 18)
        self._noise_rng = random.Random(config.seed)

    def render(
        self,
        world: World,
        crosshair: tuple[float, float],
        stats: HudStats,
        selected_target: tuple[float, float] | None = None,
    ) -> np.ndarray:
        self.surface.fill(self.config.background_color)

        for bubble in world.active_bubbles:
            pygame.draw.circle(
                self.surface,
                bubble.color,
                (round(bubble.x), round(bubble.y)),
                round(bubble.radius),
            )
            highlight = tuple(min(255, channel + 60) for channel in bubble.color)
            pygame.draw.circle(
                self.surface,
                highlight,
                (round(bubble.x - bubble.radius * 0.25), round(bubble.y - bubble.radius * 0.25)),
                max(2, round(bubble.radius * 0.22)),
            )

        if self.config.visual_noise > 0:
            self._draw_noise()

        if selected_target is not None:
            pygame.draw.circle(
                self.surface,
                (255, 255, 255),
                (round(selected_target[0]), round(selected_target[1])),
                9,
                1,
            )

        self._draw_crosshair(crosshair)
        self._draw_hud(stats, len(world.active_bubbles))

        # pygame surface arrays are width x height; transpose to image-style height x width.
        frame = pygame.surfarray.array3d(self.surface)
        return np.transpose(frame, (1, 0, 2)).copy()

    def _draw_crosshair(self, position: tuple[float, float]) -> None:
        x, y = round(position[0]), round(position[1])
        color = (255, 255, 255)
        pygame.draw.line(self.surface, color, (x - 12, y), (x + 12, y), 2)
        pygame.draw.line(self.surface, color, (x, y - 12), (x, y + 12), 2)
        pygame.draw.circle(self.surface, color, (x, y), 15, 1)

    def _draw_hud(self, stats: HudStats, active_count: int) -> None:
        lines = [
            f"Score {stats.score}",
            f"Hits {stats.hits}  Misses {stats.misses}  Acc {stats.accuracy:.1%}",
            f"RT {stats.avg_reaction_time:.2f}s  FPS {stats.fps:.1f}  Active {active_count}",
        ]
        y = 8
        for line in lines:
            text = self.font.render(line, True, (235, 240, 255))
            self.surface.blit(text, (10, y))
            y += 24

    def _draw_noise(self) -> None:
        width, height = self.surface.get_size()
        count = int(width * height * self.config.visual_noise * 0.01)
        for _ in range(count):
            x = self._noise_rng.randrange(width)
            y = self._noise_rng.randrange(height)
            shade = self._noise_rng.randrange(40, 120)
            self.surface.set_at((x, y), (shade, shade, shade))
