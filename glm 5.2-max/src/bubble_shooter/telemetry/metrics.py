"""Aggregate simulation metrics."""


class Metrics:
    def __init__(self):
        self.shots = 0
        self.hits = 0
        self.misses = 0
        self.total_distance_error = 0.0
        self.total_score = 0
        self.reaction_times: list[float] = []
        self.frame_times: list[float] = []

    def record_shot(self, event: dict) -> None:
        self.shots += 1
        if event["hit"]:
            self.hits += 1
            self.total_score += event["score_value"]
        else:
            self.misses += 1
        self.total_distance_error += event["distance_error"]

    def record_reaction(self, t: float) -> None:
        self.reaction_times.append(t)

    def record_frame(self, dt: float) -> None:
        self.frame_times.append(dt)

    @property
    def accuracy(self) -> float:
        return (self.hits / self.shots) if self.shots else 0.0

    @property
    def avg_distance_error(self) -> float:
        return self.total_distance_error / self.shots if self.shots else 0.0

    @property
    def avg_reaction(self) -> float:
        return (sum(self.reaction_times) / len(self.reaction_times)) if self.reaction_times else 0.0

    @property
    def avg_fps(self) -> float:
        if not self.frame_times:
            return 0.0
        avg_dt = sum(self.frame_times) / len(self.frame_times)
        return 1.0 / avg_dt if avg_dt > 0 else 0.0

    def summary(self) -> dict:
        return {
            "total_shots": self.shots,
            "hits": self.hits,
            "misses": self.misses,
            "accuracy": self.accuracy,
            "avg_hit_error": self.avg_distance_error,
            "avg_reaction_time": self.avg_reaction,
            "final_score": self.total_score,
            "avg_fps": self.avg_fps,
        }