"""Command-line entrypoint."""
import argparse

from .config.loader import load_config
from .sim.scenarios import get_scenario


def main() -> None:
    parser = argparse.ArgumentParser(prog="bubble_shooter", description="Rule-based bubble shooter sim")
    sub = parser.add_subparsers(dest="cmd", required=True)

    run_p = sub.add_parser("run", help="Run the simulation")
    run_p.add_argument("--config", default="configs/default.yaml")
    run_p.add_argument("--detector", choices=["sim", "cv"], default=None)
    run_p.add_argument("--scenario", default=None, help="Preset: easy | hard")
    run_p.add_argument("--max-runtime", type=float, default=0.0, help="Seconds (0 = unlimited)")

    args = parser.parse_args()

    if args.cmd == "run":
        scenario = get_scenario(args.scenario) if args.scenario else None
        cfg = load_config(args.config, scenario)
        if args.detector:
            cfg.detector.mode = args.detector
        if args.max_runtime:
            cfg.max_runtime = args.max_runtime

        from .app import BubbleShooterApp
        BubbleShooterApp(cfg).run()


if __name__ == "__main__":
    main()