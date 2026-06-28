"""Pygame renderer. Produces RGB frame for CV detector and final display."""
import numpy as np
import pygame


class Renderer:
    def __init__(self, config):
        self.config = config
        self.sim = config.simulation
        self.surface = pygame.Surface((self.sim.width, self.sim.height))
        self.font = None

    def init_font(self) -> None:
        pygame.font.init()
        self.font = pygame.font.SysFont("monospace", 16)

    def render_world(self, world) -> pygame.Surface:
        s = self.surface
        s.fill(self.sim.background_color)
        for b in world.bubbles:
            pygame.draw.circle(s, b.color, (int(b.x), int(b.y)), int(b.radius))
            pygame.draw.circle(s, (255, 255, 255), (int(b.x), int(b.y)), int(b.radius), 1)
        if self.config.noise.enabled and self.config.noise.amount > 0:
            self._apply_noise()
        return s

    def draw_overlay(self, screen, crosshair, hud_lines=None) -> None:
        cx, cy = crosshair
        pygame.draw.circle(screen, (255, 255, 0), (int(cx), int(cy)), 12, 2)
        pygame.draw.line(screen, (255, 255, 0), (cx - 16, cy), (cx + 16, cy))
        pygame.draw.line(screen, (255, 255, 0), (cx, cy - 16), (cx, cy + 16))
        if hud_lines and self.font:
            for i, line in enumerate(hud_lines):
                txt = self.font.render(line, True, (255, 255, 255))
                screen.blit(txt, (8, 8 + i * 18))

    def to_rgb_array(self) -> np.ndarray:
        arr = pygame.surfarray.array3d(self.surface)  # (W, H, 3)
        return np.transpose(arr, (1, 0, 2))            # (H, W, 3)

    def _apply_noise(self) -> None:
        amt = int(255 * self.config.noise.amount)
        if amt <= 0:
            return
        arr = pygame.surfarray.pixels3d(self.surface)
        noise = np.random.randint(-amt, amt + 1, arr.shape, dtype=np.int16)
        np.clip(arr.astype(np.int16) + noise, 0, 255, out=noise)
        arr[:] = noise.astype(np.uint8)
        del arr  # unlock surface