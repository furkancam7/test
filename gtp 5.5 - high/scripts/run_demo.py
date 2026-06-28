from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main() -> None:
    from bubble_shooter.app import BubbleShooterApp
    from bubble_shooter.config.loader import load_config
    from bubble_shooter.sim.scenarios import resolve_config_path

    parser = argparse.ArgumentParser()
    parser.add_argument("--detector", choices=["sim", "cv"], default="sim")
    parser.add_argument("--scenario", choices=["default", "hard"], default="default")
    parser.add_argument("--max-seconds", type=float)
    args = parser.parse_args()

    config = load_config(resolve_config_path(None, args.scenario))
    BubbleShooterApp(config, args.detector).run(max_seconds=args.max_seconds)


if __name__ == "__main__":
    main()
