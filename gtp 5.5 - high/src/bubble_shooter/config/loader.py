from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from bubble_shooter.config.schema import AppConfig, config_from_dict


def load_config(path: str | Path) -> AppConfig:
    config_path = Path(path)
    with config_path.open("r", encoding="utf-8") as file:
        data: dict[str, Any] = yaml.safe_load(file) or {}
    return config_from_dict(data)


def scenario_path(name: str) -> Path:
    repo_root = Path(__file__).resolve().parents[3]
    scenarios = {
        "default": repo_root / "configs" / "default.yaml",
        "hard": repo_root / "configs" / "hard_scenario.yaml",
    }
    try:
        return scenarios[name]
    except KeyError as exc:
        valid = ", ".join(sorted(scenarios))
        raise ValueError(f"Unknown scenario '{name}'. Valid scenarios: {valid}") from exc
