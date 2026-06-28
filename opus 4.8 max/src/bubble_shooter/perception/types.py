"""The common perception output type shared by every detector."""

from __future__ import annotations

from dataclasses import dataclass

from ..utils.geometry import Point, Vec2


@dataclass
class Detection:
    """A single detected bubble.

    The geometric fields (``cx``, ``cy``, ``radius``, ``confidence``) are always
    populated. The remaining fields are *optional* ground-truth or tracking
    extras: the ``sim`` detector fills ``bubble_id`` / ``lifetime_remaining`` /
    ``score_value`` exactly, while the ``cv`` detector fills ``track_id`` and
    ``vx`` / ``vy`` only when frame-to-frame tracking is enabled. Decision code
    must treat the optional fields as "maybe missing".
    """

    cx: float
    cy: float
    radius: float
    confidence: float
    vx: float = 0.0
    vy: float = 0.0
    bubble_id: int | None = None
    track_id: int | None = None
    lifetime_remaining: float | None = None
    score_value: int | None = None

    @property
    def center(self) -> Point:
        return (self.cx, self.cy)

    @property
    def velocity(self) -> Vec2:
        return (self.vx, self.vy)
