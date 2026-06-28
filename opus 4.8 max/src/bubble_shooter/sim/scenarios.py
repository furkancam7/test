"""Named difficulty presets.

When a scenario YAML file is present in the configs directory it takes
precedence (see :func:`bubble_shooter.config.loader.load_scenario`). These
in-code presets are the fallback so ``--scenario hard`` keeps working even if
the YAML is missing, and they document the intended difficulty knobs.
"""

from __future__ import annotations

from typing import Any

# Each preset is a *partial* override dict, deep-merged on top of default.yaml.
BUILTIN_SCENARIOS: dict[str, dict[str, Any]] = {
    "default": {},
    "easy": {
        "spawn": {"rate": 0.9, "max_active": 5, "speed_min": 10.0, "speed_max": 50.0},
        "shooter": {"cooldown": 0.12},
    },
    "hard": {
        "seed": 7,
        "spawn": {
            "rate": 3.0,
            "max_active": 14,
            "radius_min": 10.0,
            "radius_max": 30.0,
            "speed_min": 60.0,
            "speed_max": 220.0,
            "lifetime_min": 1.8,
            "lifetime_max": 3.5,
        },
        "physics": {"bounce": False, "grow_shrink": True},
        "noise": {"enabled": True, "amount": 0.35},
        "scoring": {"w_urgency": 1.8, "w_distance": 1.2, "w_aim_time": 1.0},
        "aim": {"mode": "proportional", "align_tolerance": 8.0},
        "shooter": {"cooldown": 0.12},
        "detector": {"cv": {"min_circularity": 0.45, "match_gate": 90.0}},
    },
}


def list_scenarios() -> list[str]:
    return sorted(BUILTIN_SCENARIOS)


def scenario_override(name: str) -> dict[str, Any]:
    """Return the override dict for ``name`` (raises on unknown names)."""
    if name not in BUILTIN_SCENARIOS:
        raise KeyError(
            f"Unknown scenario '{name}'. Known: {', '.join(list_scenarios())}"
        )
    return BUILTIN_SCENARIOS[name]
