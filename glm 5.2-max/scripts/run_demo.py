"""Convenience runner."""
import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from bubble_shooter.app import BubbleShooterApp
from bubble_shooter.config.loader import load_config


def main():
    parser = argparse.ArgumentParser(description="Run the bubble shooter demo")
    parser.add_argument("--config", default="configs/default.yaml")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--max-runtime", type=float, default=None)
    args = parser.parse_args()

    if args.headless:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

    cfg = load_config(args.config)
    if args.headless:
        cfg.headless = True
    if args.max_runtime is not None:
        cfg.max_runtime = args.max_runtime
    BubbleShooterApp(cfg).run()


if __name__ == "__main__":
    main()
