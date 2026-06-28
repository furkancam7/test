"""CSV per-shot logger."""
import csv
import time
from pathlib import Path


class TelemetryLogger:
    HEADER = [
        "timestamp", "target_id", "aim_x", "aim_y",
        "target_x", "target_y", "hit", "distance_error",
        "score_value", "active_bubbles",
    ]

    def __init__(self, config):
        self.config = config
        self.rows: list[list] = []
        self._fp = None
        self._writer = None
        if config.telemetry.log_csv:
            p = Path(config.telemetry.log_path)
            self._fp = open(p, "w", newline="")
            self._writer = csv.writer(self._fp)
            self._writer.writerow(self.HEADER)

    def log(self, event: dict, active_count: int) -> None:
        row = [
            time.time(),
            event.get("target_id", -1),
            f"{event['aim_x']:.2f}", f"{event['aim_y']:.2f}",
            f"{event['target_x']:.2f}", f"{event['target_y']:.2f}",
            int(event["hit"]),
            f"{event['distance_error']:.2f}",
            event.get("score_value", 0),
            active_count,
        ]
        self.rows.append(row)
        if self._writer:
            self._writer.writerow(row)
            self._fp.flush()

    def close(self) -> None:
        if self._fp:
            self._fp.close()
            self._fp = None