import cv2
import numpy as np

from bubble_shooter.config.schema import AppConfig
from bubble_shooter.perception.cv_detector import CVDetector


def _make_cfg():
    cfg = AppConfig()
    cfg.detector.cv_min_radius = 5
    cfg.detector.cv_max_radius = 60
    cfg.detector.cv_param1 = 50
    cfg.detector.cv_param2 = 20
    cfg.detector.cv_min_confidence = 0.1
    return cfg


def test_detects_single_filled_circle():
    cfg = _make_cfg()
    img = np.zeros((200, 200, 3), dtype=np.uint8)
    cv2.circle(img, (100, 100), 20, (0, 0, 255), -1)  # BGR red
    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

    det = CVDetector(cfg)
    dets = det.detect(rgb)
    assert len(dets) >= 1
    d = dets[0]
    assert abs(d.x - 100) < 8
    assert abs(d.y - 100) < 8
    assert abs(d.radius - 20) < 8
    assert d.confidence > 0.0


def test_no_detection_on_blank_frame():
    cfg = _make_cfg()
    img = np.zeros((200, 200, 3), dtype=np.uint8)
    det = CVDetector(cfg)
    assert det.detect(img) == []


def test_returns_empty_when_frame_is_none():
    cfg = _make_cfg()
    det = CVDetector(cfg)
    assert det.detect(None) == []