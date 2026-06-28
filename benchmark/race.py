"""ONE command to race all three bots in hard mode, side by side.

    python race.py                 # hard mode, 60s, three titled windows
    python race.py --seconds 30
    python race.py --difficulty normal

Opens three titled pygame windows (glm / gtp / opus) next to each other, each
playing the IDENTICAL shared arena (same seed → same bubbles). When the race
ends, a combined leaderboard table is shown — both in the terminal and in a
pop-up window.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from arena_core import arena_config  # noqa: E402  (bot-independent: numpy+cv2 only)

BOTS = ["glm", "gtp", "opus"]
ACCENT = {"glm": (96, 235, 120), "gtp": (96, 170, 235), "opus": (235, 150, 80)}

HUD_H = 84       # must match visual_match.HUD_H
DECO_W = 16      # approx OS window border width
DECO_H = 40      # approx OS title-bar height
GAP = 24
MARGIN = 20
TASKBAR = 56


def desktop_size() -> tuple[int, int]:
    try:
        import os
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        import pygame
        pygame.init()
        sizes = pygame.display.get_desktop_sizes()
        pygame.quit()
        return sizes[0]
    except Exception:
        return (1920, 1080)


def compute_layout(cfg) -> tuple[float, list[tuple[int, int]]]:
    """2 windows on top, 1 centered below. Auto-scales to fit the desktop."""
    screen_w, screen_h = desktop_size()
    play_w, play_h = cfg.width, cfg.height

    avail_w = screen_w - 2 * MARGIN - GAP
    avail_h = screen_h - 2 * MARGIN - GAP - TASKBAR
    scale_w = avail_w / (2 * (play_w + DECO_W))
    scale_h = (avail_h - 2 * (HUD_H + DECO_H)) / (2 * play_h)
    scale = max(0.4, min(1.0, scale_w, scale_h))

    win_w = int(play_w * scale)
    win_h = int(play_h * scale) + HUD_H
    col_step = win_w + DECO_W + GAP
    row_step = win_h + DECO_H + GAP

    group_w = 2 * win_w + DECO_W + GAP
    left = max(MARGIN, (screen_w - group_w) // 2)
    top = MARGIN
    bottom_x = max(MARGIN, (screen_w - win_w) // 2)
    positions = [
        (left, top),                      # glm  top-left
        (left + col_step, top),           # gtp  top-right
        (bottom_x, top + row_step),       # opus bottom-center
    ]
    return scale, positions


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds", type=float, default=60.0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--difficulty", default="hard", choices=["easy", "normal", "hard"])
    args = parser.parse_args()

    cfg = arena_config(args.difficulty, seconds=args.seconds, seed=args.seed)
    scale, positions = compute_layout(cfg)

    out_dir = Path(tempfile.mkdtemp(prefix="bubble_race_"))
    procs = []
    print(f"Hard race: difficulty={args.difficulty}, {args.seconds:.0f}s, seed={args.seed}")
    print(f"Layout: 2 top + 1 bottom, scale={scale:.2f}\n")
    for bot, (x, y) in zip(BOTS, positions):
        out = out_dir / f"{bot}.json"
        p = subprocess.Popen(
            [sys.executable, str(HERE / "visual_match.py"),
             "--bot", bot,
             "--seconds", str(args.seconds),
             "--seed", str(args.seed),
             "--difficulty", args.difficulty,
             "--pos", f"{x},{y}",
             "--scale", f"{scale:.4f}",
             "--out", str(out)],
        )
        procs.append((bot, p, out))

    for bot, p, _ in procs:
        p.wait()

    results = []
    for bot, _, out in procs:
        if out.exists():
            try:
                results.append(json.loads(out.read_text(encoding="utf-8")))
            except json.JSONDecodeError:
                print(f"[{bot}] produced no valid result")
        else:
            print(f"[{bot}] produced no result file (crashed?)")

    if not results:
        print("No results — nothing to rank.")
        return 1

    results.sort(key=lambda r: (r["score"], r["coverage"]), reverse=True)
    print_table(results)
    show_leaderboard_window(results)
    return 0


def print_table(results: list[dict]) -> None:
    spawned = results[0]["spawned"]
    print(f"\nBubbles spawned (identical for all): {spawned}\n")
    headers = ["#", "bot", "score", "hits", "shots", "acc", "coverage", "missed-out", "aim_err"]
    rows = []
    for i, r in enumerate(results, 1):
        rows.append([
            str(i), r["bot"], str(r["score"]), str(r["hits"]), str(r["shots"]),
            f"{r['accuracy']*100:.0f}%", f"{r['coverage']*100:.0f}%",
            str(r["expired"]), f"{r['avg_aim_error']:.1f}px",
        ])
    widths = [max(len(h), *(len(row[i]) for row in rows)) for i, h in enumerate(headers)]
    fmt = "  ".join("{:<" + str(w) + "}" for w in widths)
    print(fmt.format(*headers))
    print(fmt.format(*("-" * w for w in widths)))
    for row in rows:
        print(fmt.format(*row))
    print(f"\nWINNER: {results[0]['bot']}  ({results[0]['score']} pts)\n")


def show_leaderboard_window(results: list[dict]) -> None:
    try:
        import os
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        import pygame
    except ImportError:
        return

    pygame.init()
    W, H = 760, 360
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("LEADERBOARD - Bubble Shooter Race")
    title_font = pygame.font.SysFont("consolas", 30, bold=True)
    head_font = pygame.font.SysFont("consolas", 18, bold=True)
    row_font = pygame.font.SysFont("consolas", 18)
    small = pygame.font.SysFont("consolas", 14)
    medals = [(255, 215, 0), (192, 192, 200), (205, 127, 50)]

    cols = [("#", 30), ("bot", 230), ("score", 120), ("acc", 90), ("cleared", 110), ("aim", 100)]
    clock = pygame.time.Clock()
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_q):
                running = False

        screen.fill((18, 18, 26))
        screen.blit(title_font.render("FINAL LEADERBOARD", True, (255, 255, 255)), (24, 18))

        x0, y = 24, 78
        cx = x0
        for label, w in cols:
            screen.blit(head_font.render(label, True, (150, 150, 165)), (cx, y))
            cx += w
        y += 34

        for i, r in enumerate(results):
            color = medals[i] if i < len(medals) else (220, 220, 230)
            accent = ACCENT.get(r.get("_bot", ""), color)
            pygame.draw.rect(screen, (28, 28, 38), (16, y - 4, W - 32, 34))
            pygame.draw.rect(screen, accent, (16, y - 4, 5, 34))
            vals = [
                str(i + 1),
                r["bot"],
                str(r["score"]),
                f"{r['accuracy']*100:.0f}%",
                f"{r['coverage']*100:.0f}%",
                f"{r['avg_aim_error']:.1f}px",
            ]
            cx = x0
            for (label, w), v in zip(cols, vals):
                screen.blit(row_font.render(v, True, color), (cx, y))
                cx += w
            y += 40

        screen.blit(small.render("press ESC / Q or close to exit", True, (110, 110, 120)), (24, H - 28))
        pygame.display.flip()
        clock.tick(30)

    pygame.quit()


if __name__ == "__main__":
    raise SystemExit(main())
