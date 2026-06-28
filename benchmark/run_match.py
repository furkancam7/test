"""Run a single bot against the shared arena and report metrics.

Usage:
    python run_match.py --bot glm   [--seconds 60] [--seed 42] [--json]

Each bot lives in its own ``bubble_shooter`` package, so the three cannot be
imported in one process. This script puts exactly ONE bot's ``src`` on the path
and runs it. Because the arena is deterministic (fixed seed, pre-generated
spawns), running the bots in separate processes is still a fair comparison: each
faces the identical bubble stream.
"""

from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent

# Map short bot name -> folder containing its ``src`` package and the adapter.
BOTS = {
    "glm": ("glm 5.2-max", "agent_glm"),
    "gtp": ("gtp 5.5 - high", "agent_gtp"),
    "opus": ("opus 4.8 max", "agent_opus"),
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bot", required=True, choices=sorted(BOTS))
    parser.add_argument("--seconds", type=float, default=60.0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--json", action="store_true", help="print metrics as a single JSON line")
    args = parser.parse_args()

    folder, adapter_mod = BOTS[args.bot]
    bot_src = PROJECT_ROOT / folder / "src"
    if not bot_src.is_dir():
        print(f"bot src not found: {bot_src}", file=sys.stderr)
        return 2

    # Put this bot's package on the path BEFORE importing its adapter.
    sys.path.insert(0, str(bot_src))
    sys.path.insert(0, str(HERE))

    from arena_core import Arena, ArenaConfig  # local, bot-independent

    agent_module = importlib.import_module(adapter_mod)

    cfg = ArenaConfig(seed=args.seed, duration_s=args.seconds)
    arena = Arena(cfg)
    agent = agent_module.Agent(cfg.width, cfg.height)

    dt = cfg.dt
    steps = int(round(cfg.duration_s * cfg.fps))
    for _ in range(steps):
        arena.step(dt)
        frame = arena.render()
        aim_x, aim_y, fire = agent.act(frame, dt)
        if fire:
            arena.resolve_shot(aim_x, aim_y)

    result = arena.metrics.as_dict(getattr(agent_module, "NAME", args.bot))
    if args.json:
        print(json.dumps(result))
    else:
        print(f"\n=== {result['bot']} ===")
        for k, v in result.items():
            if k == "bot":
                continue
            print(f"  {k:14s}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
