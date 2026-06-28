from __future__ import annotations

import cv2
import numpy as np

from bubble_shooter.config.schema import CvDetectorConfig
from bubble_shooter.perception.cv_detector import CvBubbleDetector


def test_cv_detector_finds_synthetic_bubble() -> None:
    image = np.zeros((160, 220, 3), dtype=np.uint8)
    image[:] = (8, 10, 18)
    cv2.circle(image, (90, 80), 25, (55, 180, 255), -1)

    detector = CvBubbleDetector(CvDetectorConfig(min_radius=10, max_radius=40, min_area=200))
    detections = detector.detect(image)

    assert len(detections) == 1
    detection = detections[0]
    assert abs(detection.x - 90) < 2
    assert abs(detection.y - 80) < 2
    assert 23 <= detection.radius <= 27
    assert detection.confidence > 0.8
