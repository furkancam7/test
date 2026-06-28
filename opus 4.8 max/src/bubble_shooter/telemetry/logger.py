"""Per-shot event logging to CSV."""

from __future__ import annotations

import csv
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from ..config.schema import TelemetryConfig


@dataclass
class ShotEvent:
    """One fire event, with everything needed to audit the agent's decision."""

    frame: int
    timestamp: float
    target_id: int | None
    aim_x: float
    aim_y: float
    target_x: float
    target_y: float
    hit: bool
    distance_error: float
    target_score: float
    score_gain: int
    active_bubbles: int
    reaction_time: float | None


class TelemetryLogger:
    """Collects :class:`ShotEvent` rows and flushes them to a CSV file."""

    def __init__(self, cfg: TelemetryConfig) -> None:
        self.cfg = cfg
        self.events: list[ShotEvent] = []

    def log_shot(self, event: ShotEvent) -> None:
        self.events.append(event)

    def write_csv(self) -> Path | None:
        """Write all collected events; return the path (or ``None`` if disabled/empty)."""
        if not self.cfg.enabled or not self.events:
            return None
        log_dir = Path(self.cfg.log_dir)
        log_dir.mkdir(parents=True, exist_ok=True)
        path = log_dir / self.cfg.csv_name
        fieldnames = [f.name for f in fields(ShotEvent)]
        with path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            for event in self.events:
                writer.writerow(asdict(event))
        return path
