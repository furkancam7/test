"""Classical computer-vision detector (no ML).

Pipeline for the default ``contour`` method:

1. Convert the RGB frame to grayscale.
2. Threshold against the dark background to get a foreground mask.
3. Morphological open to drop salt noise / speckles.
4. Extract external contours; for each, fit a minimum enclosing circle.
5. Filter by radius range and *circularity* (how round the blob is).
6. Score a confidence from circularity and fill ratio.
7. Optionally link detections across frames to estimate velocity.

A ``hough`` method is also provided (``cv2.HoughCircles``) for comparison.
"""

from __future__ import annotations

import math

import cv2
import numpy as np

from ..config.schema import CVConfig
from ..utils.geometry import clamp, distance
from .detector import BaseDetector
from .types import Detection


class SimpleTracker:
    """Greedy nearest-neighbour tracker for per-detection velocity estimates."""

    def __init__(self, match_gate: float) -> None:
        self.match_gate = match_gate
        self._prev: list[tuple[int, float, float]] = []  # (track_id, cx, cy)
        self._next_id = 0

    def update(self, detections: list[Detection], dt: float) -> list[Detection]:
        assigned: set[int] = set()
        for det in detections:
            best_id: int | None = None
            best_dist = self.match_gate
            best_pos = (0.0, 0.0)
            for track_id, px, py in self._prev:
                if track_id in assigned:
                    continue
                d = distance(det.center, (px, py))
                if d < best_dist:
                    best_dist = d
                    best_id = track_id
                    best_pos = (px, py)
            if best_id is not None and dt > 0.0:
                det.track_id = best_id
                det.vx = (det.cx - best_pos[0]) / dt
                det.vy = (det.cy - best_pos[1]) / dt
                assigned.add(best_id)
            else:
                det.track_id = self._next_id
                self._next_id += 1
        self._prev = [(d.track_id, d.cx, d.cy) for d in detections if d.track_id is not None]
        return detections


class CVDetector(BaseDetector):
    name = "cv"
    needs_frame = True

    def __init__(self, cfg: CVConfig) -> None:
        self.cfg = cfg
        self._tracker = SimpleTracker(cfg.match_gate) if cfg.track else None

    def detect(self, observation, dt: float) -> list[Detection]:
        frame = observation  # (H, W, 3) RGB uint8
        gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
        _, mask = cv2.threshold(
            gray, self.cfg.brightness_threshold, 255, cv2.THRESH_BINARY
        )
        # Remove tiny specks so noise never reaches the contour stage.
        kernel = np.ones((3, 3), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)

        if self.cfg.method == "hough":
            detections = self._detect_hough(gray, mask)
        else:
            detections = self._detect_contours(mask)

        if self._tracker is not None:
            detections = self._tracker.update(detections, dt)
        return detections

    # -- contour method --------------------------------------------------
    def _detect_contours(self, mask: np.ndarray) -> list[Detection]:
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        detections: list[Detection] = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if area < 8.0:
                continue
            (cx, cy), radius = cv2.minEnclosingCircle(contour)
            if radius < self.cfg.min_radius or radius > self.cfg.max_radius:
                continue
            perimeter = cv2.arcLength(contour, True)
            if perimeter <= 0.0:
                continue
            circularity = clamp(4.0 * math.pi * area / (perimeter * perimeter), 0.0, 1.0)
            if circularity < self.cfg.min_circularity:
                continue
            fill = clamp(area / (math.pi * radius * radius), 0.0, 1.0)
            confidence = clamp(0.6 * circularity + 0.4 * fill, 0.0, 1.0)
            detections.append(
                Detection(cx=float(cx), cy=float(cy), radius=float(radius), confidence=confidence)
            )
        return detections

    # -- Hough method ----------------------------------------------------
    def _detect_hough(self, gray: np.ndarray, mask: np.ndarray) -> list[Detection]:
        blurred = cv2.GaussianBlur(gray, (5, 5), 1.5)
        circles = cv2.HoughCircles(
            blurred,
            cv2.HOUGH_GRADIENT,
            dp=1.2,
            minDist=max(10.0, self.cfg.min_radius * 1.5),
            param1=120,
            param2=28,
            minRadius=int(self.cfg.min_radius),
            maxRadius=int(self.cfg.max_radius),
        )
        detections: list[Detection] = []
        if circles is None:
            return detections
        for cx, cy, radius in np.round(circles[0]).astype(int):
            confidence = self._mask_fill_confidence(mask, cx, cy, radius)
            detections.append(
                Detection(cx=float(cx), cy=float(cy), radius=float(radius), confidence=confidence)
            )
        return detections

    @staticmethod
    def _mask_fill_confidence(mask: np.ndarray, cx: int, cy: int, radius: int) -> float:
        """Fraction of foreground pixels inside the circle — a stand-in confidence."""
        h, w = mask.shape[:2]
        x0, x1 = max(0, cx - radius), min(w, cx + radius + 1)
        y0, y1 = max(0, cy - radius), min(h, cy + radius + 1)
        if x1 <= x0 or y1 <= y0:
            return 0.0
        patch = mask[y0:y1, x0:x1]
        ys, xs = np.ogrid[y0:y1, x0:x1]
        inside = (xs - cx) ** 2 + (ys - cy) ** 2 <= radius * radius
        total = int(np.count_nonzero(inside))
        if total == 0:
            return 0.0
        filled = int(np.count_nonzero(patch[inside] > 0))
        return clamp(filled / total, 0.0, 1.0)
