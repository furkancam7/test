from __future__ import annotations

import csv
from pathlib import Path

from bubble_shooter.telemetry.metrics import Metrics, ShotEvent


class TelemetryLogger:
    def __init__(self, csv_path: str | None = None) -> None:
        self.csv_path = Path(csv_path) if csv_path else None
        self.events: list[ShotEvent] = []
        self.metrics = Metrics()
        self._csv_initialized = False

    def record_fps(self, fps: float) -> None:
        if fps > 0:
            self.metrics.fps_samples.append(fps)

    def record_shot(self, event: ShotEvent) -> None:
        self.events.append(event)
        self.metrics.shots += 1
        if event.hit:
            self.metrics.hits += 1
            if event.distance_error is not None:
                self.metrics.hit_errors.append(event.distance_error)
            if event.reaction_time is not None:
                self.metrics.reaction_times.append(event.reaction_time)
        else:
            self.metrics.misses += 1
        self._write_csv(event)

    def summary(self, final_score: int) -> str:
        return "\n".join(
            [
                "Run summary",
                f"  total shots: {self.metrics.shots}",
                f"  hits: {self.metrics.hits}",
                f"  misses: {self.metrics.misses}",
                f"  accuracy: {self.metrics.accuracy:.1%}",
                f"  average hit error: {self.metrics.average_hit_error:.2f}px",
                f"  average reaction time: {self.metrics.average_reaction_time:.2f}s",
                f"  final score: {final_score}",
                f"  average FPS: {self.metrics.average_fps:.1f}",
            ]
        )

    def _write_csv(self, event: ShotEvent) -> None:
        if self.csv_path is None:
            return
        self.csv_path.parent.mkdir(parents=True, exist_ok=True)
        with self.csv_path.open("a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=list(ShotEvent.__dataclass_fields__.keys()))
            if not self._csv_initialized and self.csv_path.stat().st_size == 0:
                writer.writeheader()
            writer.writerow(
                {
                    "timestamp": event.timestamp,
                    "target_id": event.target_id,
                    "aim_x": event.aim_x,
                    "aim_y": event.aim_y,
                    "target_x": event.target_x,
                    "target_y": event.target_y,
                    "hit": event.hit,
                    "distance_error": event.distance_error,
                    "selected_target_score": event.selected_target_score,
                    "active_bubble_count": event.active_bubble_count,
                    "reaction_time": event.reaction_time,
                }
            )
        self._csv_initialized = True
