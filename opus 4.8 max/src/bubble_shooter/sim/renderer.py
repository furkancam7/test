"""pygame rendering and RGB frame export.

The renderer can run head-ed (a real window) or headless (SDL "dummy" driver) —
the latter is what makes the CV detector and the test-suite work without a
display. Two distinct outputs are produced:

* :meth:`Renderer.render_perception_frame` paints *only* the world (bubbles +
  optional noise) and returns it as an ``(H, W, 3)`` RGB array. This is what the
  ``cv`` detector consumes — crucially it contains no crosshair or HUD.
* :meth:`Renderer.draw_scene` paints the full interactive view (world + detection
  overlays + target highlight + crosshair + HUD) onto the display surface.
"""

from __future__ import annotations

import os
import random
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:  # pragma: no cover - typing only
    from ..config.schema import AppConfig
    from ..decision.target_selection import Target
    from ..perception.types import Detection
    from ..telemetry.metrics import Metrics
    from ..utils.geometry import Point
    from .world import World


class Renderer:
    """Owns the pygame surfaces and draws the world and HUD."""

    def __init__(self, cfg: AppConfig, headless: bool) -> None:
        self.cfg = cfg
        self.headless = headless
        self._noise_rng = random.Random(cfg.seed + 9973)

        if headless:
            # Must be set before the display subsystem initialises.
            os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
            os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

        import pygame  # local import so pure-logic code never needs pygame

        self._pygame = pygame
        pygame.display.init()
        pygame.font.init()

        size = cfg.window.size
        if headless:
            self.screen = pygame.Surface(size)
        else:
            self.screen = pygame.display.set_mode(size)
            pygame.display.set_caption(cfg.window.title)

        # Separate surface used to build the clean perception frame.
        self._frame_surface = pygame.Surface(size)
        self._font = pygame.font.Font(None, 22)
        self._font_small = pygame.font.Font(None, 18)
        self._clock = pygame.time.Clock()

    def tick(self, fps: int) -> None:
        """Cap the real-time frame-rate in windowed mode (no-op headless)."""
        if not self.headless:
            self._clock.tick(fps)

    # -- frame export (perception) --------------------------------------
    def render_perception_frame(self, world: World) -> np.ndarray:
        """Paint the clean world and return it as an ``(H, W, 3)`` RGB array."""
        self._paint_world(self._frame_surface, world)
        return self._surface_to_rgb(self._frame_surface)

    def _surface_to_rgb(self, surface) -> np.ndarray:
        # pygame returns (W, H, 3); transpose to image-convention (H, W, 3).
        arr = self._pygame.surfarray.array3d(surface)
        return np.ascontiguousarray(np.transpose(arr, (1, 0, 2)).astype(np.uint8))

    # -- world painting --------------------------------------------------
    def _paint_world(self, surface, world: World) -> None:
        surface.fill(self.cfg.window.background)
        for bubble in world.alive_bubbles():
            center = (int(bubble.x), int(bubble.y))
            radius = max(1, int(bubble.radius))
            self._pygame.draw.circle(surface, bubble.color, center, radius)
            # A darker rim improves contrast and gives contours a clean edge.
            self._pygame.draw.circle(surface, (10, 10, 14), center, radius, 2)
        if self.cfg.noise.enabled and self.cfg.noise.amount > 0.0:
            self._paint_noise(surface)

    def _paint_noise(self, surface) -> None:
        """Sprinkle tiny bright specks the detector must learn to ignore."""
        width, height = self.cfg.window.size
        count = int(self.cfg.noise.amount * 500)
        for _ in range(count):
            x = self._noise_rng.randint(0, width - 1)
            y = self._noise_rng.randint(0, height - 1)
            shade = self._noise_rng.randint(120, 255)
            color = (shade, shade, self._noise_rng.randint(120, 255))
            size = self._noise_rng.randint(1, 2)
            self._pygame.draw.rect(surface, color, (x, y, size, size))

    # -- full interactive scene -----------------------------------------
    def draw_scene(
        self,
        world: World,
        crosshair: Point,
        metrics: Metrics,
        target: Target | None = None,
        detections: list[Detection] | None = None,
        shot_fx: tuple[Point, bool] | None = None,
    ) -> None:
        self._paint_world(self.screen, world)
        if detections:
            self._draw_detections(detections)
        if target is not None:
            self._draw_target(target)
        if shot_fx is not None:
            self._draw_shot_fx(*shot_fx)
        self._draw_crosshair(crosshair)
        self._draw_hud(world, metrics)

    def _draw_detections(self, detections: list[Detection]) -> None:
        for det in detections:
            self._pygame.draw.circle(
                self.screen, (90, 90, 110),
                (int(det.cx), int(det.cy)), max(1, int(det.radius)), 1,
            )

    def _draw_target(self, target: Target) -> None:
        cx, cy = int(target.center[0]), int(target.center[1])
        ring = max(2, int(target.radius) + 5)
        self._pygame.draw.circle(self.screen, (255, 230, 90), (cx, cy), ring, 2)
        ax, ay = int(target.aim_point[0]), int(target.aim_point[1])
        self._pygame.draw.line(self.screen, (255, 230, 90), (cx, cy), (ax, ay), 1)

    def _draw_shot_fx(self, point: Point, hit: bool) -> None:
        color = (90, 240, 120) if hit else (240, 90, 90)
        self._pygame.draw.circle(self.screen, color, (int(point[0]), int(point[1])), 14, 2)

    def _draw_crosshair(self, crosshair: Point) -> None:
        x, y = int(crosshair[0]), int(crosshair[1])
        color = (240, 240, 245)
        self._pygame.draw.line(self.screen, color, (x - 12, y), (x - 4, y), 2)
        self._pygame.draw.line(self.screen, color, (x + 4, y), (x + 12, y), 2)
        self._pygame.draw.line(self.screen, color, (x, y - 12), (x, y - 4), 2)
        self._pygame.draw.line(self.screen, color, (x, y + 4), (x, y + 12), 2)
        self._pygame.draw.circle(self.screen, color, (x, y), 3, 1)

    def _draw_hud(self, world: World, metrics: Metrics) -> None:
        lines = [
            f"Score: {metrics.score}",
            f"Shots: {metrics.shots}  Hits: {metrics.hits}  Miss: {metrics.misses}",
            f"Accuracy: {metrics.accuracy * 100:5.1f}%",
            f"Avg err: {metrics.avg_hit_error:5.1f} px",
            f"Avg reaction: {metrics.avg_reaction_time * 1000:4.0f} ms",
            f"FPS: {metrics.avg_fps:4.0f}",
            f"Active: {world.active_count}   Escaped: {world.escaped_total}",
        ]
        panel = self._pygame.Surface((250, 20 * len(lines) + 12))
        panel.set_alpha(170)
        panel.fill((0, 0, 0))
        self.screen.blit(panel, (8, 8))
        for i, text in enumerate(lines):
            surf = self._font.render(text, True, (235, 235, 240))
            self.screen.blit(surf, (16, 14 + i * 20))

    # -- window plumbing -------------------------------------------------
    def present(self) -> None:
        if not self.headless:
            self._pygame.display.flip()

    def poll_quit(self) -> bool:
        """Return True if the user asked to close the window (QUIT / ESC)."""
        if self.headless:
            return False
        pygame = self._pygame
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return True
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return True
        return False

    def close(self) -> None:
        self._pygame.quit()
