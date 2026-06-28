from __future__ import annotations

from pathlib import Path


def replay_placeholder(path: str | Path) -> str:
    return f"Replay support is planned; shot log available at {Path(path)}"
