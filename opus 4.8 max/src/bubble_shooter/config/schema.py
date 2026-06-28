"""Typed, validated configuration schema (pydantic v2).

The whole application is driven by :class:`AppConfig`. Every tunable knob lives
here with a sensible default, so a YAML file only needs to specify the fields it
wants to override. Validation catches typos and out-of-range values early.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Color = tuple[int, int, int]


class _Base(BaseModel):
    # Forbid unknown keys so a misspelled YAML field fails loudly instead of
    # being silently ignored.
    model_config = ConfigDict(extra="forbid")


class WindowConfig(_Base):
    width: int = Field(960, gt=0)
    height: int = Field(720, gt=0)
    title: str = "Bubble Shooter - Rule-Based Agent"
    fps: int = Field(60, gt=0)
    background: Color = (12, 12, 20)

    @property
    def size(self) -> tuple[int, int]:
        return (self.width, self.height)


class SpawnConfig(_Base):
    rate: float = Field(1.4, ge=0.0, description="Average bubbles spawned per second.")
    max_active: int = Field(8, gt=0)
    radius_min: float = Field(18.0, gt=0.0)
    radius_max: float = Field(46.0, gt=0.0)
    speed_min: float = Field(20.0, ge=0.0)
    speed_max: float = Field(90.0, ge=0.0)
    lifetime_min: float = Field(3.5, gt=0.0)
    lifetime_max: float = Field(7.0, gt=0.0)
    score_min: int = Field(10, ge=0)
    score_max: int = Field(50, ge=0)


class PhysicsConfig(_Base):
    bounce: bool = True
    gravity: float = 0.0
    grow_shrink: bool = False
    grow_rate_min: float = -6.0
    grow_rate_max: float = 6.0
    radius_floor: float = Field(8.0, gt=0.0)
    radius_ceil: float = Field(70.0, gt=0.0)


class NoiseConfig(_Base):
    enabled: bool = False
    amount: float = Field(0.0, ge=0.0, le=1.0)
    allow_overlap: bool = True


class ScoringWeights(_Base):
    w_radius: float = 1.0
    w_confidence: float = 0.8
    w_urgency: float = 1.2
    w_distance: float = 1.0
    w_aim_time: float = 0.6
    w_center: float = 0.2


class RulesConfig(_Base):
    min_confidence: float = Field(0.35, ge=0.0, le=1.0)
    min_radius: float = Field(6.0, ge=0.0)
    require_reachable: bool = True
    sticky_bonus: float = Field(0.10, ge=0.0)


class AimConfig(_Base):
    mode: Literal["instant", "smooth", "proportional"] = "smooth"
    max_speed: float = Field(1400.0, gt=0.0)
    kp: float = Field(12.0, gt=0.0)
    align_tolerance: float = Field(10.0, gt=0.0)
    lead: bool = True


class ShooterConfig(_Base):
    cooldown: float = Field(0.18, ge=0.0)


class CVConfig(_Base):
    method: Literal["contour", "hough"] = "contour"
    brightness_threshold: int = Field(40, ge=0, le=255)
    min_radius: float = Field(8.0, gt=0.0)
    max_radius: float = Field(80.0, gt=0.0)
    min_circularity: float = Field(0.55, ge=0.0, le=1.0)
    track: bool = True
    match_gate: float = Field(60.0, gt=0.0)


class DetectorConfig(_Base):
    mode: Literal["sim", "cv"] = "sim"
    cv: CVConfig = Field(default_factory=CVConfig)


class TelemetryConfig(_Base):
    enabled: bool = True
    log_dir: str = "runs"
    csv_name: str = "shots.csv"
    replay: bool = False
    replay_name: str = "replay.jsonl"


class AppConfig(_Base):
    """Root configuration object for a single run."""

    seed: int = 42
    max_frames: int = Field(0, ge=0, description="0 = unbounded (interactive).")
    headless: bool = False

    window: WindowConfig = Field(default_factory=WindowConfig)
    spawn: SpawnConfig = Field(default_factory=SpawnConfig)
    physics: PhysicsConfig = Field(default_factory=PhysicsConfig)
    noise: NoiseConfig = Field(default_factory=NoiseConfig)
    scoring: ScoringWeights = Field(default_factory=ScoringWeights)
    rules: RulesConfig = Field(default_factory=RulesConfig)
    aim: AimConfig = Field(default_factory=AimConfig)
    shooter: ShooterConfig = Field(default_factory=ShooterConfig)
    detector: DetectorConfig = Field(default_factory=DetectorConfig)
    telemetry: TelemetryConfig = Field(default_factory=TelemetryConfig)

    @property
    def dt(self) -> float:
        """Fixed simulation timestep derived from the target FPS."""
        return 1.0 / float(self.window.fps)
