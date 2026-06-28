"""Fire decision + hit resolution against the World."""
from ..utils.geometry import distance
from .cooldown import Cooldown


class Shooter:
    def __init__(self, config):
        self.config = config
        self.cc = config.control
        self.cooldown = Cooldown(self.cc.cooldown)

    def update(self, dt: float) -> None:
        self.cooldown.update(dt)

    def can_fire(self) -> bool:
        return self.cc.fire_when_aligned and self.cooldown.can_fire()

    def try_fire(self, target, aimer, world) -> dict | None:
        if target is None:
            return None
        if not self.cooldown.can_fire():
            return None
        if not aimer.aligned_with(target.x, target.y):
            return None

        # Resolve against the actual simulation state.
        bubble = world.get_bubble_at(aimer.x, aimer.y, tolerance=self.cc.tolerance)
        hit = bubble is not None
        dist_err = distance(aimer.x, aimer.y, target.x, target.y)
        target_id = target.source_id if target.source_id >= 0 else (bubble.id if bubble else -1)
        score_value = bubble.score_value if bubble else 0

        if hit and bubble is not None:
            world.kill_bubble(bubble.id)

        self.cooldown.trigger()
        return {
            "aim_x": aimer.x,
            "aim_y": aimer.y,
            "target_x": target.x,
            "target_y": target.y,
            "target_id": target_id,
            "distance_error": dist_err,
            "hit": hit,
            "score_value": score_value,
        }