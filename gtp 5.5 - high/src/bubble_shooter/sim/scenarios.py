from __future__ import annotations

from pathlib import Path

from bubble_shooter.config.loader import scenario_path


def resolve_config_path(config: str | None, scenario: str | None) -> Path:
    if config:
        return Path(config)
    if scenario:
        return scenario_path(scenario)
    return scenario_path("default")
