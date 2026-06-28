"""Per-frame motion, border handling and lifetime/size integration for bubbles.

Pure functions operating on a :class:`Bubble` in place — no global state, easy to
reason about and unit-test.
"""

from __future__ import annotations

from ..config.schema import PhysicsConfig
from ..utils.geometry import clamp
from .entities import Bubble

Bounds = tuple[int, int]  # (width, height)


def step_bubble(bubble: Bubble, dt: float, bounds: Bounds, cfg: PhysicsConfig) -> None:
    """Advance a single bubble by ``dt`` seconds."""
    width, height = bounds

    # Optional gravity (kept at 0 by default; available for experimentation).
    bubble.vy += cfg.gravity * dt

    bubble.x += bubble.vx * dt
    bubble.y += bubble.vy * dt

    if cfg.grow_shrink and bubble.grow_rate != 0.0:
        bubble.radius = clamp(
            bubble.radius + bubble.grow_rate * dt,
            cfg.radius_floor,
            cfg.radius_ceil,
        )

    if cfg.bounce:
        _reflect_off_borders(bubble, width, height)

    bubble.age += dt


def _reflect_off_borders(bubble: Bubble, width: int, height: int) -> None:
    """Bounce the bubble off the window edges, keeping it fully inside."""
    r = bubble.radius
    if bubble.x - r < 0.0:
        bubble.x = r
        bubble.vx = abs(bubble.vx)
    elif bubble.x + r > width:
        bubble.x = width - r
        bubble.vx = -abs(bubble.vx)

    if bubble.y - r < 0.0:
        bubble.y = r
        bubble.vy = abs(bubble.vy)
    elif bubble.y + r > height:
        bubble.y = height - r
        bubble.vy = -abs(bubble.vy)


def is_fully_off_screen(bubble: Bubble, bounds: Bounds) -> bool:
    """True when the bubble has drifted completely outside the window."""
    width, height = bounds
    r = bubble.radius
    return (
        bubble.x + r < 0.0
        or bubble.x - r > width
        or bubble.y + r < 0.0
        or bubble.y - r > height
    )
