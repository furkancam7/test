from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from bubble_shooter.config.schema import CvDetectorConfig
from bubble_shooter.perception.types import Detection
from bubble_shooter.sim.world import World


@dataclass(slots=True)
class _Track:
    center: tuple[float, float]
    last_seen: int


class CvBubbleDetector:
    def __init__(self, config: CvDetectorConfig | None = None) -> None:
        self.config = config or CvDetectorConfig()
        self._frame_index = 0
        self._tracks: dict[int, _Track] = {}
        self._next_track_id = 1

    def detect(self, frame: np.ndarray, world: World | None = None) -> list[Detection]:
        self._frame_index += 1
        hsv = cv2.cvtColor(frame, cv2.COLOR_RGB2HSV)
        lower = np.array([0, self.config.saturation_threshold, self.config.value_threshold])
        upper = np.array([179, 255, 255])
        mask = cv2.inRange(hsv, lower, upper)
        mask = cv2.medianBlur(mask, 5)
        kernel = np.ones((3, 3), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        detections: list[Detection] = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if area < self.config.min_area:
                continue
            (x, y), radius = cv2.minEnclosingCircle(contour)
            if not self.config.min_radius <= radius <= self.config.max_radius:
                continue

            circle_area = np.pi * radius * radius
            fill_ratio = float(area / circle_area) if circle_area > 0 else 0.0
            confidence = max(0.0, min(1.0, fill_ratio))
            track_id, velocity = self._assign_track((float(x), float(y)))
            detections.append(
                Detection(
                    x=float(x),
                    y=float(y),
                    radius=float(radius),
                    confidence=confidence,
                    source_id=track_id,
                    vx=velocity[0],
                    vy=velocity[1],
                )
            )

        self._drop_stale_tracks()
        detections.sort(key=lambda item: item.confidence * item.radius, reverse=True)
        return detections

    def _assign_track(
        self, center: tuple[float, float]
    ) -> tuple[int, tuple[float | None, float | None]]:
        best_id: int | None = None
        best_dist = float("inf")
        for track_id, track in self._tracks.items():
            dist = float(np.hypot(center[0] - track.center[0], center[1] - track.center[1]))
            if dist < best_dist and dist < 40:
                best_id = track_id
                best_dist = dist

        if best_id is None:
            track_id = self._next_track_id
            self._next_track_id += 1
            self._tracks[track_id] = _Track(center=center, last_seen=self._frame_index)
            return track_id, (None, None)

        previous = self._tracks[best_id]
        dt_frames = max(1, self._frame_index - previous.last_seen)
        velocity = (
            (center[0] - previous.center[0]) / dt_frames,
            (center[1] - previous.center[1]) / dt_frames,
        )
        self._tracks[best_id] = _Track(center=center, last_seen=self._frame_index)
        return best_id, velocity

    def _drop_stale_tracks(self) -> None:
        stale = [
            track_id
            for track_id, track in self._tracks.items()
            if self._frame_index - track.last_seen > 15
        ]
        for track_id in stale:
            del self._tracks[track_id]
