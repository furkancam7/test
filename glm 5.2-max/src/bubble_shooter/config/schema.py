"""Strongly-typed configuration using dataclasses (no external validation deps)."""
from dataclasses import dataclass, field
from typing import List, Tuple


@dataclass
class SimulationConfig:
    width: int = 1024
    height: int = 768
    fps: int = 60
    background_color: Tuple[int, int, int] = (15, 15, 25)
    seed: int = 42


@dataclass
class BubbleConfig:
    spawn_rate: float = 1.5          # bubbles per second
    max_active: int = 12
    speed_range: Tuple[float, float] = (30.0, 120.0)
    radius_range: Tuple[float, float] = (18.0, 40.0)
    lifetime_range: Tuple[float, float] = (4.0, 8.0)
    score_value: int = 100
    colors: List[Tuple[int, int, int]] = field(
        default_factory=lambda: [
            (255, 80, 80), (80, 200, 255), (255, 220, 80),
            (140, 255, 120), (220, 120, 255),
        ]
    )
    bounce: bool = True
    overlap_allowed: bool = False
    shrink_over_time: bool = False


@dataclass
class NoiseConfig:
    enabled: bool = False
    amount: float = 0.0   # 0..1, fraction of 255


@dataclass
class DetectorConfig:
    mode: str = "sim"            # "sim" | "cv"
    cv_blur: int = 5
    cv_min_radius: int = 8
    cv_max_radius: int = 80
    cv_param1: int = 50
    cv_param2: int = 25
    cv_min_confidence: float = 0.3


@dataclass
class DecisionWeights:
    w_radius: float = 1.0
    w_confidence: float = 1.0
    w_urgency: float = 1.5
    w_distance: float = 1.0
    w_aim_time: float = 0.8


@dataclass
class DecisionConfig:
    weights: DecisionWeights = field(default_factory=DecisionWeights)
    min_score: float = 0.05
    max_aim_time: float = 2.0   # seconds (normalization)


@dataclass
class ControlConfig:
    aim_mode: str = "smooth"     # "instant" | "smooth" | "proportional"
    aim_speed: float = 1400.0    # pixels per second (for smooth/proportional cap)
    proportional_gain: float = 8.0
    tolerance: float = 6.0       # pixels considered "aligned"
    cooldown: float = 0.25       # seconds between shots
    fire_when_aligned: bool = True


@dataclass
class TelemetryConfig:
    log_csv: bool = True
    log_path: str = "telemetry.csv"
    print_summary: bool = True
    record_replay: bool = False
    replay_path: str = "replay.json"


@dataclass
class AppConfig:
    simulation: SimulationConfig = field(default_factory=SimulationConfig)
    bubble: BubbleConfig = field(default_factory=BubbleConfig)
    noise: NoiseConfig = field(default_factory=NoiseConfig)
    detector: DetectorConfig = field(default_factory=DetectorConfig)
    decision: DecisionConfig = field(default_factory=DecisionConfig)
    control: ControlConfig = field(default_factory=ControlConfig)
    telemetry: TelemetryConfig = field(default_factory=TelemetryConfig)
    headless: bool = False
    max_runtime: float = 0.0     # 0 = unlimited