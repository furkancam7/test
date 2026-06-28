"""Optional frame-by-frame replay capture (JSON Lines).

When enabled, one JSON object is written per frame capturing the crosshair and
every alive bubble. This is enough to re-plot or post-analyse a run without
re-running the simulation. Kept deliberately lightweight.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ..config.schema import TelemetryConfig

if TYPE_CHECKING:  # pragma: no cover
    from ..sim.world import World
    from ..utils.geometry import Point


class ReplayRecorder:
    def __init__(self, cfg: TelemetryConfig) -> None:
        self.cfg = cfg
        self.enabled = cfg.replay
        self._frames: list[dict[str, Any]] = []

    def record(self, frame: int, time: float, world: World, crosshair: Point) -> None:
        if not self.enabled:
            return
        self._frames.append(
            {
                "frame": frame,
                "time": round(time, 4),
                "crosshair": [round(crosshair[0], 2), round(crosshair[1], 2)],
                "bubbles": [
                    {
                        "id": b.id,
                        "x": round(b.x, 2),
                        "y": round(b.y, 2),
                        "r": round(b.radius, 2),
                    }
                    for b in world.alive_bubbles()
                ],
            }
        )

    def save(self) -> Path | None:
        if not self.enabled or not self._frames:
            return None
        log_dir = Path(self.cfg.log_dir)
        log_dir.mkdir(parents=True, exist_ok=True)
        path = log_dir / self.cfg.replay_name
        with path.open("w", encoding="utf-8") as fh:
            for frame in self._frames:
                fh.write(json.dumps(frame) + "\n")
        return path


def load_replay(path: str | Path) -> list[dict[str, Any]]:
    """Load a replay JSONL file back into a list of frame dicts."""
    frames: list[dict[str, Any]] = []
    with Path(path).open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                frames.append(json.loads(line))
    return frames
