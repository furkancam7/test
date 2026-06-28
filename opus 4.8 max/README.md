# Bubble Shooter — Rule-Based Agent

A self-contained 2D **simulation/game** where coloured bubbles spawn, drift,
optionally grow/shrink and expire, and an **autonomous rule-based agent**
perceives the scene, picks the best target, aims a crosshair and fires.

> **No machine learning.** Perception is classical computer vision (OpenCV) or
> exact simulation state. Decisions come from explicit, configurable scoring
> rules. There are no neural networks, no YOLO, and no external game automation —
> everything happens inside our own pygame simulation.

This is a desktop toy/benchmark for studying perception → decision → control
loops. It is **not** related to any real-world weapon, drone or actuator.

---

## Project goal

Build a clean, modular, testable environment in which a *rule-based* agent must:

1. **Observe** a frame (or the simulation state).
2. **Detect** the visible bubbles.
3. **Select** the best one to shoot using a transparent scoring policy.
4. **Aim** the crosshair toward it.
5. **Decide** whether to fire (alignment + cooldown).
6. **Record** telemetry and metrics.

The same agent works against two interchangeable perception backends — a
ground-truth `sim` detector and a classical `cv` detector — which makes it easy
to separate "is the *policy* wrong?" from "is *perception* wrong?".

---

## Architecture

```
frame / world ─► perception ─► decision ─► control ─► shot
                 (Detection)   (Target)    (aim+fire)   │
        ▲                                               ▼
        └──────────────── sim.World (ground truth) ◄────┘
                                  │
                            telemetry / metrics
```

Layers are strictly separated; the agent never touches the world directly — it
only ever sees `Detection` objects, so perception is fully swappable.

| Layer | Package | Responsibility |
|-------|---------|----------------|
| Simulation | `sim/` | `entities` (Bubble), `physics` (motion/bounce/lifetime), `world` (spawn/cull/shot resolution), `renderer` (pygame + RGB frame export), `scenarios` |
| Perception | `perception/` | `types` (Detection), `detector` (interface + factory), `sim_state_detector` (ground truth), `cv_detector` (OpenCV) |
| Decision | `decision/` | `scoring` (weighted factors), `rules` (hard admissibility), `target_selection` (pick best + lead) |
| Control | `control/` | `aimer` (instant/smooth/proportional), `cooldown`, `shooter` (fire decision) |
| Telemetry | `telemetry/` | `logger` (per-shot CSV), `metrics` (aggregates), `replay` (JSONL capture) |
| Config | `config/` | `schema` (pydantic models), `loader` (YAML deep-merge) |
| Utils | `utils/` | `geometry` (vectors), `timing` (fixed-step clock, FPS) |
| App | `app.py`, `cli.py` | agent loop + run driver, Typer CLI |

Key data types: `Bubble`, `Detection`, `Target`, `AgentStep`, `ShotEvent`,
`Metrics`.

The simulation uses a **fixed timestep** (`dt = 1 / window.fps`) driven by a
seeded RNG, so any run is fully deterministic and reproducible.

---

## Installation

Requires **Python 3.10+**.

```bash
cd bubble_shooter_rb

# (recommended) a virtual environment
python -m venv .venv && source .venv/bin/activate

# install dependencies
pip install -r requirements.txt
#   ... or install the package itself (exposes the `bubble-shooter` command):
pip install -e .

# dev extras (tests + linters)
pip install -e ".[dev]"
```

Dependencies: `pygame`, `opencv-python`, `numpy`, `pydantic`, `pyyaml`, `typer`.

---

## Running

The CLI lives at `bubble_shooter.cli`. From the repo root (so `configs/` and
`src/` resolve), either install the package or prefix with `PYTHONPATH=src`.

### Sim-state detector (ground truth — best for validating the policy)

```bash
python -m bubble_shooter.cli run --config configs/default.yaml --detector sim
```

### CV detector (classical OpenCV on the rendered frame)

```bash
python -m bubble_shooter.cli run --config configs/default.yaml --detector cv
```

### Harder scenario

```bash
python -m bubble_shooter.cli run --scenario hard --detector cv
```

### Headless / batch (no window — for CI, benchmarking, or no display)

```bash
python -m bubble_shooter.cli run --scenario hard --detector cv --headless --max-frames 600
```

### Other

```bash
python -m bubble_shooter.cli scenarios          # list builtin scenarios
python scripts/run_demo.py sim                  # quick launcher (auto-headless if no display)
```

Controls in windowed mode: the agent plays itself; press **Esc** or close the
window to stop and print the summary.

---

## Tuning via configs

All behaviour is driven by YAML, deep-merged on top of the schema defaults in
[`config/schema.py`](src/bubble_shooter/config/schema.py). A scenario file only
needs to specify the fields it overrides. The main knobs:

| Group | Fields | Effect |
|-------|--------|--------|
| `spawn` | `rate`, `max_active`, `radius_min/max`, `speed_min/max`, `lifetime_min/max`, `score_min/max` | Difficulty: how many, how big, how fast, how long-lived |
| `physics` | `bounce`, `gravity`, `grow_shrink`, `grow_rate_*` | Bounce off walls vs escape; animate radius |
| `noise` | `enabled`, `amount`, `allow_overlap` | Distractor speckles in the frame; overlapping spawns |
| `scoring` | `w_radius`, `w_confidence`, `w_urgency`, `w_distance`, `w_aim_time`, `w_center` | Target-selection weights |
| `rules` | `min_confidence`, `min_radius`, `require_reachable`, `sticky_bonus` | Hard filters + anti-jitter |
| `aim` | `mode` (`instant`/`smooth`/`proportional`), `max_speed`, `kp`, `align_tolerance`, `lead` | How the crosshair moves |
| `shooter` | `cooldown` | Minimum seconds between shots |
| `detector` | `mode`, `cv.method` (`contour`/`hough`), `cv.brightness_threshold`, `cv.min/max_radius`, `cv.min_circularity`, `cv.track`, `cv.match_gate` | Perception backend + CV tuning |

CLI flags `--detector`, `--scenario`, `--seed`, `--headless`, `--max-frames`
override the file at the highest precedence.

---

## How rule-based target selection works

Selection runs in three stages (see [`decision/`](src/bubble_shooter/decision/)):

**1. Hard rules** (`rules.passes_hard_rules`) — a detection is *admissible* only if:
- `confidence >= min_confidence`,
- `radius >= min_radius`,
- if `require_reachable` and the lifetime is known: the estimated time to aim is
  less than the time left before the bubble disappears (don't chase the
  un-catchable).

**2. Scoring** (`scoring.score_detection`) — every admissible detection gets a
weighted score from factors all normalised to `[0, 1]`:

```
score =  w_radius     * normalized_radius        # bigger = easier
       + w_confidence * confidence               # trust strong detections
       + w_urgency    * urgency                  # about to vanish? prioritise
       - w_distance   * normalized_distance      # far from crosshair = costly
       - w_aim_time   * normalized_aim_time      # slow to aim at = costly
       - w_center     * normalized_center_dist   # mild centre preference
```

- `urgency = 1 − remaining_lifetime / lifetime_horizon` (0 when the lifetime is
  unknown, e.g. the CV detector cannot see it).
- `aim_time = distance / aim.max_speed` (0 in `instant` mode).

**3. Pick + stick + lead** (`target_selection.TargetSelector`) — the highest
score wins. The currently-engaged target gets a small `sticky_bonus` so the
agent doesn't oscillate between two similar bubbles. For the winner an
**aim point** is computed that *leads* a moving target by its estimated aim time
(`predicted = center + velocity · lead_time`), so crosshair and bubble meet
instead of chase.

**Aiming & firing** — the `Aimer` moves the crosshair (`instant` snaps,
`smooth` moves at capped speed, `proportional` is a P-controller). The `Shooter`
fires only when (a) a target exists, (b) the cooldown has elapsed, and (c) the
crosshair is within `align_tolerance` of the aim point *or* already inside the
bubble. Hits are resolved against **ground truth** by `World.evaluate_shot`
(point-in-circle), independent of what perception reported.

---

## How metrics are calculated

Every fired shot emits a `ShotEvent` (logged to `runs/shots.csv`):
`frame, timestamp, target_id, aim_x/y, target_x/y, hit, distance_error,
target_score, score_gain, active_bubbles, reaction_time`.

Aggregates (`telemetry/metrics.py`) printed at the end of a run:

| Metric | Definition |
|--------|------------|
| **Total shots** | number of fire events |
| **Hits / Misses** | shots that did / didn't overlap a bubble at fire time |
| **Accuracy** | `hits / shots` |
| **Final score** | sum of `score_value` of every bubble hit |
| **Avg hit error** | mean pixel distance between the aim point and the hit bubble's centre (over hits) |
| **Avg reaction time** | mean of `hit_time − bubble_spawn_time` (over hits): how quickly the agent dispatches a fresh bubble |
| **Avg FPS** | rolling real-time throughput (capped to `window.fps` in windowed mode; uncapped headless) |
| **Spawned / Escaped** | bubbles created / that disappeared on their own without being shot |

> Accuracy is typically very high because the shooter only fires when it is
> aligned — wasted opportunities show up as **escaped** bubbles rather than as
> misses. Lower the cooldown, raise spawn `rate`/`speed`, or shorten `lifetime`
> to put the agent under pressure.

Enable `telemetry.replay: true` to also capture a per-frame `runs/replay.jsonl`.

---

## Testing

```bash
pytest
```

Covers geometry (distance / point-in-circle / convergence), the scoring &
selection ordering (closer/bigger/urgent wins, weights flip the choice,
unreachable filtered, stickiness), cooldown timing, aimer convergence for all
three modes, and the CV detector on synthetic frames (single/multiple circles,
noise rejection, radius filtering, velocity tracking, Hough). All tests run
**headless and without pygame** (pure logic + OpenCV), so they pass in CI.

Lint/format: `ruff check src tests scripts` (black-compatible, line length 100).

---

## Known limitations

- **CV perception is intentionally simple.** Bright, well-separated, roughly
  circular blobs on a dark background. Heavily overlapping bubbles can merge into
  one contour; very low contrast or extreme noise will degrade detection. The
  `hough` method is provided for comparison but `contour` is the robust default.
- **CV cannot see lifetime or score.** `urgency` and exact score are only
  available to the `sim` detector; in `cv` mode those scoring factors are zero /
  unknown, so the policy leans on size, distance and confidence.
- **Velocity from CV is a 1-frame finite difference** via a greedy
  nearest-neighbour tracker — noisy under occlusion or fast crossings.
- **The agent is single-target and greedy per frame** (no multi-shot planning,
  no path optimisation over future spawns).
- **A real window needs a display.** Headless mode uses SDL's dummy driver; it
  renders to an offscreen surface (which is exactly how the CV detector gets its
  frames in batch mode).

---

## Future improvements

- Smarter tracking (Kalman / IoU association) for stable velocity and IDs.
- Multi-target planning: order shots to maximise expected score before bubbles
  escape (assignment / scheduling instead of greedy argmax).
- HSV colour segmentation and watershed splitting for overlapping bubbles.
- A scoring "explainer" overlay (live per-factor contribution bars).
- `matplotlib` post-run plots from the CSV/JSONL (accuracy over time, score
  rate, reaction-time histogram).
- A small parameter sweep / benchmark harness over scenarios and weights.

---

## Repository layout

```
bubble_shooter_rb/
├── README.md
├── pyproject.toml
├── requirements.txt
├── configs/
│   ├── default.yaml
│   └── hard_scenario.yaml
├── src/bubble_shooter/
│   ├── app.py            # agent loop + run driver
│   ├── cli.py            # Typer CLI
│   ├── config/           # schema.py, loader.py
│   ├── sim/              # entities, physics, world, renderer, scenarios
│   ├── perception/       # types, detector, sim_state_detector, cv_detector
│   ├── decision/         # scoring, rules, target_selection
│   ├── control/          # aimer, shooter, cooldown
│   ├── telemetry/        # logger, metrics, replay
│   └── utils/            # geometry, timing
├── tests/                # geometry, target_selection, cooldown, aimer, cv_detector
└── scripts/run_demo.py
```

## License

MIT.
