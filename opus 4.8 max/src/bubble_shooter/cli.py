"""Command-line interface (Typer).

Examples
--------
    python -m bubble_shooter.cli run --config configs/default.yaml --detector sim
    python -m bubble_shooter.cli run --config configs/default.yaml --detector cv
    python -m bubble_shooter.cli run --scenario hard --detector cv
    python -m bubble_shooter.cli run --scenario hard --detector cv --headless --max-frames 600
    python -m bubble_shooter.cli scenarios
"""

from __future__ import annotations

import typer

from .config.loader import resolve_config
from .sim.scenarios import list_scenarios

app = typer.Typer(
    add_completion=False,
    help="Rule-based bubble-shooting simulation with an autonomous agent.",
)


@app.command()
def run(
    config: str = typer.Option("configs/default.yaml", help="Path to a YAML config file."),
    detector: str | None = typer.Option(
        None, help="Override detector mode: 'sim' (ground truth) or 'cv' (classical vision)."
    ),
    scenario: str | None = typer.Option(
        None, help="Named scenario (e.g. 'hard'); overrides --config base difficulty."
    ),
    seed: int | None = typer.Option(None, help="Override the RNG seed."),
    headless: bool = typer.Option(False, help="Run without a window (batch / CI)."),
    max_frames: int | None = typer.Option(
        None, help="Stop after N frames (0 = unbounded in windowed mode)."
    ),
    configs_dir: str = typer.Option("configs", help="Directory holding the YAML configs."),
) -> None:
    """Run the simulation with the rule-based agent."""
    if detector is not None and detector not in {"sim", "cv"}:
        raise typer.BadParameter("detector must be 'sim' or 'cv'")

    cfg = resolve_config(
        config=config,
        scenario=scenario,
        detector=detector,
        seed=seed,
        headless=headless,
        max_frames=max_frames,
        configs_dir=configs_dir,
    )

    # Imported here so `scenarios` / `--help` don't pay the pygame import cost.
    from .app import App

    typer.echo(
        f"Running: detector={cfg.detector.mode}  scenario={scenario or 'default'}  "
        f"seed={cfg.seed}  headless={cfg.headless}"
    )
    application = App(cfg)
    metrics = application.run()

    typer.echo(metrics.format_summary(
        spawned=application.world.spawned_total,
        escaped=application.world.escaped_total,
    ))
    if application.telemetry_path is not None:
        typer.echo(f"Shot log written to: {application.telemetry_path}")
    if application.replay_path is not None:
        typer.echo(f"Replay written to:   {application.replay_path}")


@app.command()
def scenarios() -> None:
    """List the builtin difficulty scenarios."""
    typer.echo("Available scenarios:")
    for name in list_scenarios():
        typer.echo(f"  - {name}")


def main() -> None:
    app()


if __name__ == "__main__":
    main()
