# bubble_shooter_rb

A modular, testable **perceive → decide → control** pipeline for a 2D bubble-shooter
simulation. Built as a reference "robotics-brain"-style stack: the simulator produces a
world, a perception layer turns it into observations, a decision layer picks a target,
and a control layer aims and fires.

The architecture intentionally mirrors a real autonomous-system loop so each stage can be
swapped or tested in isolation:

```
   sim ──▶ perception ──▶ decision ──▶ control ──▶ sim
   (world)   (detections)   (target)    (shot)
```

## Layout

```
bubble_shooter/
  config/       config schema + YAML loader
  sim/          entities, physics, world, renderer, scenarios
  perception/   detector interface + sim-state and CV implementations
  decision/     scoring, target selection, firing rules
  control/      aimer, shooter, cooldown
  telemetry/    logger, metrics, replay
  utils/        geometry, timing
```

## Quickstart

```bash
# install (editable)
pip install -e .

# run the demo with the default scenario
python scripts/run_demo.py --config configs/default.yaml

# harder scenario
python scripts/run_demo.py --config configs/hard_scenario.yaml --headless
```

Or via the console entry point:

```bash
bubble-shooter --config configs/default.yaml
```

## Testing

```bash
pip install -e ".[dev]"
pytest -q
```

## Design notes

- **Perception is an interface.** `SimStateDetector` cheats by reading the world directly
  (ground truth); `CVDetector` works only from the rendered RGB frame. Swapping between
  them changes nothing downstream — the decision layer only ever sees `Detection` objects.
- **Decision is pure.** `target_selection` and `scoring` are side-effect-free functions of
  the detection list, which makes them trivially unit-testable.
- **Control is rate-limited.** The `Cooldown` gates the `Shooter` so the agent can't fire
  every tick; `Aimer` converts a chosen target into an aim angle.

See module docstrings for details.
