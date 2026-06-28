"""Aggregate run metrics, derived live from shot events and frame timings."""

from __future__ import annotations

from dataclasses import dataclass, field

from .logger import ShotEvent


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


@dataclass
class Metrics:
    shots: int = 0
    hits: int = 0
    misses: int = 0
    score: int = 0
    hit_errors: list[float] = field(default_factory=list)
    reaction_times: list[float] = field(default_factory=list)
    fps_samples: list[float] = field(default_factory=list)

    def record_shot(self, event: ShotEvent) -> None:
        self.shots += 1
        if event.hit:
            self.hits += 1
            self.score += event.score_gain
            self.hit_errors.append(event.distance_error)
            if event.reaction_time is not None:
                self.reaction_times.append(event.reaction_time)
        else:
            self.misses += 1

    def record_fps(self, fps: float) -> None:
        if fps > 0.0:
            self.fps_samples.append(fps)

    @property
    def accuracy(self) -> float:
        return self.hits / self.shots if self.shots > 0 else 0.0

    @property
    def avg_hit_error(self) -> float:
        return _mean(self.hit_errors)

    @property
    def avg_reaction_time(self) -> float:
        return _mean(self.reaction_times)

    @property
    def avg_fps(self) -> float:
        return _mean(self.fps_samples)

    def summary(self) -> dict[str, float]:
        return {
            "shots": self.shots,
            "hits": self.hits,
            "misses": self.misses,
            "accuracy": self.accuracy,
            "score": self.score,
            "avg_hit_error_px": self.avg_hit_error,
            "avg_reaction_time_s": self.avg_reaction_time,
            "avg_fps": self.avg_fps,
        }

    def format_summary(self, *, spawned: int = 0, escaped: int = 0) -> str:
        lines = [
            "=" * 40,
            "  RUN SUMMARY",
            "=" * 40,
            f"  Total shots     : {self.shots}",
            f"  Hits            : {self.hits}",
            f"  Misses          : {self.misses}",
            f"  Accuracy        : {self.accuracy * 100:.1f}%",
            f"  Final score     : {self.score}",
            f"  Avg hit error   : {self.avg_hit_error:.2f} px",
            f"  Avg reaction    : {self.avg_reaction_time * 1000:.0f} ms",
            f"  Avg FPS         : {self.avg_fps:.1f}",
        ]
        if spawned or escaped:
            lines.append(f"  Bubbles spawned : {spawned}")
            lines.append(f"  Bubbles escaped : {escaped}")
        lines.append("=" * 40)
        return "\n".join(lines)
