"""Moves the crosshair toward the selected target."""
import math


class Aimer:
    def __init__(self, config):
        self.config = config
        self.cc = config.control
        self.x = config.simulation.width / 2.0
        self.y = config.simulation.height / 2.0

    def reset(self, x: float, y: float) -> None:
        self.x = x
        self.y = y

    def update(self, target_x: float, target_y: float, dt: float) -> None:
        mode = self.cc.aim_mode
        if mode == "instant":
            self.x = target_x
            self.y = target_y
            return

        dx = target_x - self.x
        dy = target_y - self.y
        dist = math.hypot(dx, dy)
        if dist < 1e-6:
            return

        if mode == "proportional":
            gain = self.cc.proportional_gain
            vx = dx * gain
            vy = dy * gain
            sp = math.hypot(vx, vy)
            if sp > self.cc.aim_speed:
                scale = self.cc.aim_speed / sp
                vx *= scale
                vy *= scale
            self.x += vx * dt
            self.y += vy * dt
        else:  # "smooth" - constant max speed
            max_step = self.cc.aim_speed * dt
            if dist <= max_step:
                self.x = target_x
                self.y = target_y
            else:
                self.x += dx / dist * max_step
                self.y += dy / dist * max_step

    def aligned_with(self, tx: float, ty: float, tolerance: float = None) -> bool:
        tol = tolerance if tolerance is not None else self.cc.tolerance
        return math.hypot(tx - self.x, ty - self.y) <= tol