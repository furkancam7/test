"""Scenario presets, deep-merged on top of a YAML config."""

HARD = {
    "bubble": {
        "spawn_rate": 3.0,
        "max_active": 20,
        "speed_range": [80.0, 220.0],
        "radius_range": [10.0, 28.0],
        "lifetime_range": [2.0, 4.5],
        "bounce": True,
        "shrink_over_time": True,
    },
    "noise": {"enabled": True, "amount": 0.05},
    "control": {"cooldown": 0.18, "aim_speed": 1800.0, "tolerance": 5.0},
}

EASY = {
    "bubble": {
        "spawn_rate": 0.8,
        "max_active": 6,
        "speed_range": [20.0, 60.0],
        "radius_range": [25.0, 45.0],
        "lifetime_range": [6.0, 10.0],
    },
    "control": {"cooldown": 0.35, "aim_speed": 1000.0},
}

SCENARIOS = {"hard": HARD, "easy": EASY}


def get_scenario(name: str):
    return SCENARIOS.get(name.lower()) if name else None