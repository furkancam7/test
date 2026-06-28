# Rule-Based Bubble Shooter Simulation

A 2D desktop simulation where bubbles appear, move, expire, and are shot by an autonomous rule-based agent. This project uses only simulation state and classical computer vision. It does not use machine learning, external game automation, real weapons, drones, or physical actuators.

## Architecture

- `sim`: world state, bubbles, movement, spawning, collision, and pygame rendering
- `perception`: swappable detectors
  - `sim_state_detector`: reads exact simulation state for debugging
  - `cv_detector`: detects rendered bubbles using OpenCV thresholding and contours
- `decision`: configurable rule scoring and target selection
- `control`: crosshair aiming, shot alignment, and cooldown handling
- `telemetry`: shot logs, aggregate metrics, and CSV output
- `config`: YAML loading and typed dataclass configuration

## Install

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e .[dev]
```

Or:

```bash
pip install -r requirements.txt
pip install -e .
```

## Run

Simulation-state detector:

```bash
python -m bubble_shooter.cli run --config configs/default.yaml --detector sim
```

Computer-vision detector:

```bash
python -m bubble_shooter.cli run --config configs/default.yaml --detector cv
```

Hard scenario:

```bash
python -m bubble_shooter.cli run --scenario hard --detector cv
```

Quick script:

```bash
python scripts/run_demo.py --detector sim
```

## Configuration

YAML configs control window size, spawn rate, speed, bubble radius, lifetime, visual noise, aiming behavior, cooldown, detector settings, decision weights, and telemetry output.

Key fields:

- `simulation.spawn_rate_per_sec`: expected bubbles spawned per second
- `simulation.max_active_bubbles`: cap on visible bubbles
- `simulation.radius_min` / `radius_max`: bubble size range
- `simulation.bounce`: bounce on borders when `true`, expire off-screen when `false`
- `agent.aim_mode`: `instant`, `smooth`, or `proportional`
- `agent.cooldown_sec`: minimum time between shots
- `decision.weights`: target scoring coefficients
- `perception.cv.min_radius` / `max_radius`: contour filtering limits

## Rule-Based Target Selection

Each detection receives a score:

```text
score =
  w_radius * normalized_radius
  + w_confidence * confidence
  + w_urgency * urgency
  - w_distance * normalized_distance
  - w_aim_time * estimated_aim_time
```

The selector prefers bubbles that are large, high-confidence, urgent, and close to the current crosshair. Urgency is derived from known remaining lifetime when using simulation-state detection. The CV detector may not know lifetime or IDs, so those terms naturally fall back to neutral values.

## Metrics

Each shot logs:

- timestamp
- selected target ID if known
- aim position
- target position
- hit or miss
- distance error
- selected target score
- active bubble count

The end-of-run summary prints total shots, hits, misses, accuracy, average hit error, average reaction time, final score, and average FPS. CSV logging is enabled by `telemetry.csv_path`.

## Tests

```bash
pytest
```

Tests cover geometry helpers, target scoring order, cooldown behavior, aimer convergence, and CV detection on a synthetic rendered image.

## Known Limitations

- The CV detector is tuned for bright colored bubbles on a dark background.
- Overlapping bubbles may merge into one contour in CV mode.
- CV-mode target IDs and lifetimes are estimates or unavailable.
- The agent is rule-based and greedy; it does not plan multi-shot sequences.

## Future Improvements

- Add contour splitting for overlapping circles.
- Add Kalman-style classical tracking for CV detections.
- Add replay playback and chart generation.
- Add scenario sweeps for benchmarking detector and controller settings.
