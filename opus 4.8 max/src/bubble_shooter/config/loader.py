"""Loading and merging of YAML configuration into a validated :class:`AppConfig`.

Resolution order (lowest precedence first):

1. Schema defaults (``AppConfig`` field defaults).
2. ``configs/default.yaml`` — always used as the base when present.
3. The chosen scenario file (e.g. ``hard_scenario.yaml``) or a builtin preset.
4. An explicit ``--config`` file.
5. CLI overrides (detector mode, seed, headless, max_frames).

Each layer is a *partial* dict that is deep-merged on top of the previous one.
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import yaml

from .schema import AppConfig

DEFAULT_CONFIG_NAME = "default.yaml"


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Recursively merge ``override`` into ``base`` (returns a new dict)."""
    result = copy.deepcopy(base)
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def load_yaml(path: str | Path) -> dict[str, Any]:
    """Load a YAML file into a dict (empty file -> empty dict)."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"Config file {path} must contain a mapping at the top level")
    return data


def _configs_dir(configs_dir: str | Path | None) -> Path:
    return Path(configs_dir) if configs_dir is not None else Path("configs")


def _base_dict(configs_dir: Path) -> dict[str, Any]:
    """Load ``default.yaml`` if it exists, else start from an empty layer."""
    default_path = configs_dir / DEFAULT_CONFIG_NAME
    return load_yaml(default_path) if default_path.exists() else {}


def load_config(path: str | Path, configs_dir: str | Path | None = None) -> AppConfig:
    """Load ``path`` merged on top of ``default.yaml`` and validate."""
    configs_dir = _configs_dir(configs_dir)
    merged = _base_dict(configs_dir)
    requested = Path(path)
    # Avoid merging default.yaml onto itself twice.
    if requested.resolve() != (configs_dir / DEFAULT_CONFIG_NAME).resolve():
        merged = deep_merge(merged, load_yaml(requested))
    return AppConfig(**merged)


def load_scenario(name: str, configs_dir: str | Path | None = None) -> AppConfig:
    """Load a named scenario (``default.yaml`` base + scenario overrides).

    Falls back to a builtin preset dict when no matching YAML file exists.
    """
    # Imported here to avoid a circular import (sim.scenarios -> config).
    from ..sim.scenarios import scenario_override

    configs_dir = _configs_dir(configs_dir)
    merged = _base_dict(configs_dir)

    candidate = configs_dir / f"{name}_scenario.yaml"
    if candidate.exists():
        merged = deep_merge(merged, load_yaml(candidate))
    else:
        merged = deep_merge(merged, scenario_override(name))
    return AppConfig(**merged)


def resolve_config(
    *,
    config: str | Path | None = None,
    scenario: str | None = None,
    detector: str | None = None,
    seed: int | None = None,
    headless: bool | None = None,
    max_frames: int | None = None,
    configs_dir: str | Path | None = None,
) -> AppConfig:
    """Build the final :class:`AppConfig` from CLI-style inputs."""
    if scenario:
        cfg = load_scenario(scenario, configs_dir=configs_dir)
    elif config:
        cfg = load_config(config, configs_dir=configs_dir)
    else:
        # No file given: schema defaults, optionally topped with default.yaml.
        base = _base_dict(_configs_dir(configs_dir))
        cfg = AppConfig(**base)

    # CLI overrides win over everything. update() returns a validated copy.
    overrides: dict[str, Any] = {}
    if detector is not None:
        overrides["detector"] = {**cfg.detector.model_dump(), "mode": detector}
    if seed is not None:
        overrides["seed"] = seed
    if headless is not None:
        overrides["headless"] = headless
    if max_frames is not None:
        overrides["max_frames"] = max_frames

    if overrides:
        cfg = AppConfig(**deep_merge(cfg.model_dump(), overrides))
    return cfg
