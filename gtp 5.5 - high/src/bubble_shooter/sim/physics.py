from __future__ import annotations

from bubble_shooter.sim.entities import Bubble


def update_bubble(bubble: Bubble, dt: float, width: int, height: int, bounce: bool) -> None:
    bubble.x += bubble.vx * dt
    bubble.y += bubble.vy * dt

    if bounce:
        if bubble.x - bubble.radius < 0:
            bubble.x = bubble.radius
            bubble.vx = abs(bubble.vx)
        elif bubble.x + bubble.radius > width:
            bubble.x = width - bubble.radius
            bubble.vx = -abs(bubble.vx)

        if bubble.y - bubble.radius < 0:
            bubble.y = bubble.radius
            bubble.vy = abs(bubble.vy)
        elif bubble.y + bubble.radius > height:
            bubble.y = height - bubble.radius
            bubble.vy = -abs(bubble.vy)
    else:
        outside_x = bubble.x + bubble.radius < 0 or bubble.x - bubble.radius > width
        outside_y = bubble.y + bubble.radius < 0 or bubble.y - bubble.radius > height
        if outside_x or outside_y:
            bubble.alive = False
