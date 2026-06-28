from __future__ import annotations

import argparse

from bubble_shooter.app import BubbleShooterApp
from bubble_shooter.config.loader import load_config
from bubble_shooter.sim.scenarios import resolve_config_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="bubble-shooter", description="Rule-based bubble shooter")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="run the pygame simulation")
    run_parser.add_argument("--config", help="path to YAML config")
    run_parser.add_argument("--scenario", choices=["default", "hard"], help="named scenario")
    run_parser.add_argument("--detector", choices=["sim", "cv"], default="sim")
    run_parser.add_argument("--max-seconds", type=float, help="optional automated stop time")
    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "run":
        config_path = resolve_config_path(args.config, args.scenario)
        config = load_config(config_path)
        BubbleShooterApp(config, args.detector).run(max_seconds=args.max_seconds)


if __name__ == "__main__":
    main()
