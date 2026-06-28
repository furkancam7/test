from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class ShotEvent:
    timestamp: float
    target_id: int | None
    aim_x: float
    aim_y: float
    target_x: float | None
    target_y: float | None
    hit: bool
    distance_error: float | None
    selected_target_score: float | None
    active_bubble_count: int
    reaction_time: float | None = None


@dataclass(slots=True)
class Metrics:
    shots: int = 0
    hits: int = 0
    misses: int = 0
    hit_errors: list[float] = field(default_factory=list)
    reaction_times: list[float] = field(default_factory=list)
    fps_samples: list[float] = field(default_factory=list)

    @property
    def accuracy(self) -> float:
        return self.hits / self.shots if self.shots else 0.0

    @property
    def average_hit_error(self) -> float:
        return sum(self.hit_errors) / len(self.hit_errors) if self.hit_errors else 0.0

    @property
    def average_reaction_time(self) -> float:
        return sum(self.reaction_times) / len(self.reaction_times) if self.reaction_times else 0.0

    @property
    def average_fps(self) -> float:
        return sum(self.fps_samples) / len(self.fps_samples) if self.fps_samples else 0.0
