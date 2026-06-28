"""Unit tests for the classical CV detector on synthetic frames."""

import cv2
import numpy as np

from bubble_shooter.config.schema import CVConfig
from bubble_shooter.perception.cv_detector import CVDetector

BG = (12, 12, 20)  # same dark background the simulation uses


def make_frame(width=320, height=240, circles=()):
    """Build an (H, W, 3) RGB frame with filled circles ``(cx, cy, r, color)``."""
    img = np.zeros((height, width, 3), np.uint8)
    img[:] = BG
    for cx, cy, r, color in circles:
        cv2.circle(img, (cx, cy), r, color, -1)
    return img


def test_detects_single_circle():
    frame = make_frame(circles=[(160, 120, 30, (60, 200, 200))])
    detector = CVDetector(CVConfig(track=False))
    dets = detector.detect(frame, dt=1 / 60)
    assert len(dets) == 1
    d = dets[0]
    assert abs(d.cx - 160) < 3
    assert abs(d.cy - 120) < 3
    assert abs(d.radius - 30) < 4
    assert d.confidence > 0.7


def test_detects_multiple_circles():
    frame = make_frame(
        circles=[(80, 80, 22, (235, 64, 52)), (240, 160, 28, (96, 235, 52))]
    )
    detector = CVDetector(CVConfig(track=False))
    dets = detector.detect(frame, dt=1 / 60)
    assert len(dets) == 2


def test_single_pixel_noise_is_filtered():
    frame = make_frame(circles=[(160, 120, 30, (60, 200, 200))])
    frame[10, 10] = (255, 255, 255)  # lone bright speck
    frame[200, 300] = (255, 255, 255)
    detector = CVDetector(CVConfig(track=False))
    dets = detector.detect(frame, dt=1 / 60)
    assert len(dets) == 1  # specks removed by morphology / radius filter


def test_too_small_circle_is_rejected():
    frame = make_frame(circles=[(160, 120, 5, (60, 200, 200))])
    detector = CVDetector(CVConfig(track=False, min_radius=8.0))
    dets = detector.detect(frame, dt=1 / 60)
    assert dets == []


def test_tracker_estimates_velocity():
    detector = CVDetector(CVConfig(track=True, match_gate=80.0))
    dt = 0.1

    first = detector.detect(make_frame(circles=[(100, 120, 30, (60, 200, 200))]), dt)
    assert len(first) == 1
    track_id = first[0].track_id

    # Same bubble, shifted +18 px in x over dt seconds -> vx ~ 180 px/s.
    second = detector.detect(make_frame(circles=[(118, 120, 30, (60, 200, 200))]), dt)
    assert len(second) == 1
    d = second[0]
    assert d.track_id == track_id            # linked to the same track
    assert abs(d.vx - 180.0) < 30.0
    assert abs(d.vy) < 12.0


def test_hough_method_finds_circle():
    frame = make_frame(circles=[(160, 120, 30, (60, 200, 200))])
    detector = CVDetector(CVConfig(method="hough", track=False))
    dets = detector.detect(frame, dt=1 / 60)
    assert any(abs(d.cx - 160) < 14 and abs(d.cy - 120) < 14 for d in dets)
