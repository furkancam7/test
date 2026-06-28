#!/usr/bin/env python3
"""Tiny convenience launcher for a windowed demo.

Equivalent to::

    python -m bubble_shooter.cli run --config configs/default.yaml --detector sim

but runnable directly (``python scripts/run_demo.py``). Falls back to a short
headless run automatically when no display is available, so it never hangs in a
terminal-only environment.

Usage:
    python scripts/run_demo.py [sim|cv] [scenario]
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Make `src/` importable when run straight from a checkout (no install needed).
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bubble_shooter.app import App  # noqa: E402
from bubble_shooter.config.loader import resolve_config  # noqa: E402


def main() -> None:
    detector = sys.argv[1] if len(sys.argv) > 1 else "sim"
    scenario = sys.argv[2] if len(sys.argv) > 2 else None

    has_display = bool(os.environ.get("DISPLAY")) or sys.platform in {"win32", "darwin"}
    headless = not has_display

    cfg = resolve_config(
        config=str(ROOT / "configs" / "default.yaml"),
        scenario=scenario,
        detector=detector,
        headless=headless,
        max_frames=600 if headless else None,
        configs_dir=str(ROOT / "configs"),
    )

    if headless:
        print("No display detected -> running a short headless demo (600 frames).")

    app = App(cfg)
    metrics = app.run()
    print(metrics.format_summary(
        spawned=app.world.spawned_total, escaped=app.world.escaped_total
    ))


if __name__ == "__main__":
    main()
