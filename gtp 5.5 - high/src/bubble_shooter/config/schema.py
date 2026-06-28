from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal


@dataclass(slots=True)
class WindowConfig:
    width: int = 960
    height: int = 640
    fps: int = 60
    title: str = "Rule-Based Bubble Shooter"


@dataclass(slots=True)
class SimulationConfig:
    seed: int | None = 7
    spawn_rate_per_sec: float = 1.8
    max_active_bubbles: int = 10
    radius_min: float = 16
    radius_max: float = 42
    speed_min: float = 35
    speed_max: float = 95
    lifetime_min: float = 4.0
    lifetime_max: float = 8.0
    bounce: bool = True
    allow_overlap: bool = True
    visual_noise: float = 0.01
    background_color: tuple[int, int, int] = (8, 10, 18)


@dataclass(slots=True)
class AgentConfig:
    aim_mode: Literal["instant", "smooth", "proportional"] = "smooth"
    max_aim_speed: float = 820
    proportional_gain: float = 8.0
    fire_tolerance: float = 7.0
    cooldown_sec: float = 0.22
    start_position: tuple[float, float] = (480, 320)


@dataclass(slots=True)
class DecisionWeights:
    radius: float = 0.35
    confidence: float = 0.25
    urgency: float = 0.25
    distance: float = 0.25
    aim_time: float = 0.15


@dataclass(slots=True)
class DecisionConfig:
    max_expected_radius: float = 50
    weights: DecisionWeights = field(default_factory=DecisionWeights)


@dataclass(slots=True)
class CvDetectorConfig:
    min_radius: float = 8
    max_radius: float = 70
    min_area: float = 120
    saturation_threshold: int = 60
    value_threshold: int = 70


@dataclass(slots=True)
class PerceptionConfig:
    cv: CvDetectorConfig = field(default_factory=CvDetectorConfig)


@dataclass(slots=True)
class TelemetryConfig:
    csv_path: str | None = "runs/shot_log.csv"


@dataclass(slots=True)
class AppConfig:
    window: WindowConfig = field(default_factory=WindowConfig)
    simulation: SimulationConfig = field(default_factory=SimulationConfig)
    agent: AgentConfig = field(default_factory=AgentConfig)
    decision: DecisionConfig = field(default_factory=DecisionConfig)
    perception: PerceptionConfig = field(default_factory=PerceptionConfig)
    telemetry: TelemetryConfig = field(default_factory=TelemetryConfig)


def _tuple(value: Any, fallback: tuple[Any, ...]) -> tuple[Any, ...]:
    if value is None:
        return fallback
    return tuple(value)


def config_from_dict(data: dict[str, Any]) -> AppConfig:
    window_data = data.get("window", {})
    sim_data = data.get("simulation", {})
    agent_data = data.get("agent", {})
    decision_data = data.get("decision", {})
    weights_data = decision_data.get("weights", {})
    perception_data = data.get("perception", {})
    cv_data = perception_data.get("cv", {})
    telemetry_data = data.get("telemetry", {})

    return AppConfig(
        window=WindowConfig(**window_data),
        simulation=SimulationConfig(
            **{
                **sim_data,
                "background_color": _tuple(sim_data.get("background_color"), (8, 10, 18)),
            }
        ),
        agent=AgentConfig(
            **{
                **agent_data,
                "start_position": _tuple(agent_data.get("start_position"), (480, 320)),
            }
        ),
        decision=DecisionConfig(
            max_expected_radius=decision_data.get("max_expected_radius", 50),
            weights=DecisionWeights(**weights_data),
        ),
        perception=PerceptionConfig(cv=CvDetectorConfig(**cv_data)),
        telemetry=TelemetryConfig(**telemetry_data),
    )
