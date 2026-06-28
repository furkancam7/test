"""Pure physics step functions (no state)."""
from .entities import Bubble


def step_bubble(b: Bubble, dt: float, width: int, height: int, bounce: bool = True) -> None:
    """Advance a single bubble by dt seconds."""
    b.x += b.vx * dt
    b.y += b.vy * dt
    b.age += dt

    if bounce:
        if b.x - b.radius < 0:
            b.x = b.radius
            b.vx = -b.vx
        elif b.x + b.radius > width:
            b.x = width - b.radius
            b.vx = -b.vx
        if b.y - b.radius < 0:
            b.y = b.radius
            b.vy = -b.vy
        elif b.y + b.radius > height:
            b.y = height - b.radius
            b.vy = -b.vy
    else:
        margin = b.radius + 5
        if b.x < -margin or b.x > width + margin or b.y < -margin or b.y > height + margin:
            b.alive = False

    if b.lifetime > 0 and b.age >= b.lifetime:
        b.alive = False