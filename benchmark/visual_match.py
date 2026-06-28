"""Run ONE bot visually (a titled pygame window) against the shared arena.

Spawned by ``race.py`` once per bot. The window position is set so the three
sit side by side. Writes final metrics as JSON to ``--out`` when the race ends.

The bot sees ONLY ``arena.render()`` (the same frame we display), so the visual
race and the fairness guarantees stay consistent.
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent

BOTS = {
    "glm": ("glm 5.2-max", "agent_glm"),
    "gtp": ("gtp 5.5 - high", "agent_gtp"),
    "opus": ("opus 4.8 max", "agent_opus"),
}

HUD_H = 84  # top strip for the title + live stats


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bot", required=True, choices=sorted(BOTS))
    parser.add_argument("--seconds", type=float, default=60.0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--difficulty", default="hard")
    parser.add_argument("--pos", default="40,60", help="window 'x,y'")
    parser.add_argument("--scale", type=float, default=1.0, help="display scale (perception is unaffected)")
    parser.add_argument("--out", required=True, help="path to write JSON metrics")
    args = parser.parse_args()

    # Must be set before pygame imports SDL.
    os.environ.setdefault("SDL_VIDEO_WINDOW_POS", args.pos)
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

    folder, adapter_mod = BOTS[args.bot]
    bot_src = PROJECT_ROOT / folder / "src"
    sys.path.insert(0, str(bot_src))
    sys.path.insert(0, str(HERE))

    import pygame

    from arena_core import Arena, arena_config

    agent_module = importlib.import_module(adapter_mod)
    name = getattr(agent_module, "NAME", args.bot)

    cfg = arena_config(args.difficulty, seconds=args.seconds, seed=args.seed)
    arena = Arena(cfg)
    agent = agent_module.Agent(cfg.width, cfg.height)

    pygame.init()
    scale = max(0.2, args.scale)
    play_w = int(cfg.width * scale)
    play_h = int(cfg.height * scale)
    win_w, win_h = play_w, play_h + HUD_H
    screen = pygame.display.set_mode((win_w, win_h))
    pygame.display.set_caption(name)
    title_font = pygame.font.SysFont("consolas", 22, bold=True)
    hud_font = pygame.font.SysFont("consolas", 16)
    big_font = pygame.font.SysFont("consolas", 30, bold=True)
    clock = pygame.time.Clock()

    # A stable colour per bot for the title bar.
    accent = {
        "glm": (96, 235, 120),
        "gtp": (96, 170, 235),
        "opus": (235, 150, 80),
    }[args.bot]

    dt = cfg.dt
    steps = int(round(cfg.duration_s * cfg.fps))
    aim_x, aim_y = cfg.width / 2.0, cfg.height / 2.0
    running = True
    for _ in range(steps):
        if not running:
            break
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        arena.step(dt)
        frame = arena.render()  # (H, W, 3) RGB
        aim_x, aim_y, fire = agent.act(frame, dt)
        if fire:
            arena.resolve_shot(aim_x, aim_y)

        # -- draw ----------------------------------------------------------
        surf = pygame.image.frombuffer(frame.tobytes(), (cfg.width, cfg.height), "RGB")
        if scale != 1.0:
            surf = pygame.transform.smoothscale(surf, (play_w, play_h))
        screen.fill((22, 22, 30))
        screen.blit(surf, (0, HUD_H))

        # CV overlay: exactly what THIS bot perceived this frame. The bot never
        # receives ground-truth positions — these rings are its own estimates.
        for dx, dy, dr in getattr(agent, "detections", ()):
            pygame.draw.circle(
                screen, (205, 205, 220),
                (int(dx * scale), int(dy * scale) + HUD_H),
                max(2, int(dr * scale)), 1,
            )
        tgt = getattr(agent, "target", None)
        if tgt is not None:
            pygame.draw.circle(
                screen, accent,
                (int(tgt[0] * scale), int(tgt[1] * scale) + HUD_H),
                max(3, int(tgt[2] * scale)), 3,
            )

        # crosshair
        cx, cy = int(aim_x * scale), int(aim_y * scale) + HUD_H
        pygame.draw.line(screen, (255, 255, 255), (cx - 11, cy), (cx + 11, cy), 2)
        pygame.draw.line(screen, (255, 255, 255), (cx, cy - 11), (cx, cy + 11), 2)
        pygame.draw.circle(screen, accent, (cx, cy), 13, 2)

        # HUD strip
        pygame.draw.rect(screen, (16, 16, 22), (0, 0, win_w, HUD_H))
        pygame.draw.rect(screen, accent, (0, 0, 6, HUD_H))
        m = arena.metrics
        t_left = max(0.0, cfg.duration_s - arena.time)
        screen.blit(title_font.render(name, True, accent), (16, 8))
        screen.blit(big_font.render(f"{m.score}", True, (255, 255, 255)), (win_w - 110, 6))
        screen.blit(hud_font.render("score", True, (150, 150, 160)), (win_w - 110, 44))
        line = f"t-{t_left:4.1f}s  hits {m.hits}/{m.shots}  acc {m.accuracy*100:4.0f}%  miss-out {m.expired}"
        screen.blit(hud_font.render(line, True, (200, 200, 210)), (16, 52))

        legend = hud_font.render("ring=detected  bold=target", True, (130, 130, 145))
        screen.blit(legend, (10, win_h - 22))

        pygame.display.flip()
        clock.tick(cfg.fps)

    result = arena.metrics.as_dict(name)
    result["_bot"] = args.bot
    Path(args.out).write_text(json.dumps(result), encoding="utf-8")

    # Hold the final frame briefly with a banner so the window doesn't just vanish.
    end_t = pygame.time.get_ticks()
    while pygame.time.get_ticks() - end_t < 2500:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                break
        banner = big_font.render("RACE OVER", True, (255, 230, 120))
        screen.blit(banner, (win_w // 2 - banner.get_width() // 2, HUD_H + play_h // 2 - 20))
        pygame.display.flip()
        clock.tick(30)

    pygame.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
