"""Run all three bots against the identical shared arena and print a leaderboard.

Each bot runs in its own subprocess (their packages share the name
``bubble_shooter`` and cannot coexist in one interpreter). The arena config and
seed are identical for all three, so the comparison is fair.

Usage:
    python compare.py [--seconds 60] [--seed 42]
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE / "run_match.py"
BOTS = ["glm", "gtp", "opus"]


def run_one(bot: str, seconds: float, seed: int) -> dict | None:
    proc = subprocess.run(
        [sys.executable, str(RUN), "--bot", bot, "--seconds", str(seconds),
         "--seed", str(seed), "--json"],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        print(f"[{bot}] FAILED (exit {proc.returncode})")
        if proc.stderr.strip():
            print("  " + proc.stderr.strip().replace("\n", "\n  "))
        return None
    line = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else ""
    try:
        return json.loads(line)
    except json.JSONDecodeError:
        print(f"[{bot}] could not parse output:\n{proc.stdout}\n{proc.stderr}")
        return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds", type=float, default=60.0)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    print(f"Arena: seed={args.seed}, duration={args.seconds}s — identical for every bot.\n")
    results = []
    for bot in BOTS:
        print(f"running {bot} ...", flush=True)
        r = run_one(bot, args.seconds, args.seed)
        if r:
            results.append(r)

    if not results:
        print("\nNo results.")
        return 1

    spawned = results[0]["spawned"]
    print(f"\nBubbles spawned (same for all): {spawned}\n")

    headers = ["bot", "score", "hits", "shots", "accuracy", "coverage", "expired", "aim_err"]
    rows = []
    for r in sorted(results, key=lambda x: x["score"], reverse=True):
        rows.append([
            r["bot"],
            str(r["score"]),
            str(r["hits"]),
            str(r["shots"]),
            f"{r['accuracy'] * 100:.1f}%",
            f"{r['coverage'] * 100:.1f}%",
            str(r["expired"]),
            f"{r['avg_aim_error']:.1f}px",
        ])

    widths = [max(len(h), *(len(row[i]) for row in rows)) for i, h in enumerate(headers)]
    fmt = "  ".join("{:<" + str(w) + "}" for w in widths)
    print(fmt.format(*headers))
    print(fmt.format(*("-" * w for w in widths)))
    for row in rows:
        print(fmt.format(*row))

    winner = max(results, key=lambda x: x["score"])
    print(f"\nLeader by score: {winner['bot']} ({winner['score']} pts, "
          f"{winner['coverage'] * 100:.1f}% of bubbles cleared)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
