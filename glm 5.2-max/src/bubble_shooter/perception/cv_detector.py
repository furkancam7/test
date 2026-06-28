"""Classical-CV detector: Hough circles + saturation-based confidence."""
from typing import List, Optional

import cv2
import numpy as np

from .detector import Detector
from .types import Detection


class CVDetector(Detector):
    def __init__(self, config):
        self.config = config
        self.cv_cfg = config.detector

    def detect(self, frame: Optional[object] = None, world=None) -> List[Detection]:
        if frame is None:
            return []
        rgb = frame
        if rgb.dtype != np.uint8:
            rgb = (rgb * 255).astype(np.uint8)

        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)

        blur = self.cv_cfg.cv_blur
        if blur and blur > 1:
            gray = cv2.GaussianBlur(gray, (blur, blur), 0)

        circles = cv2.HoughCircles(
            gray,
            cv2.HOUGH_GRADIENT,
            dp=1.2,
            minDist=max(2 * self.cv_cfg.cv_min_radius, 10),
            param1=self.cv_cfg.cv_param1,
            param2=self.cv_cfg.cv_param2,
            minRadius=self.cv_cfg.cv_min_radius,
            maxRadius=self.cv_cfg.cv_max_radius,
        )

        dets: List[Detection] = []
        if circles is None:
            return dets

        circles = np.round(circles[0]).astype(int)
        for c in circles:
            x, y, r = int(c[0]), int(c[1]), int(c[2])
            conf = self._confidence(rgb, x, y, r)
            if conf < self.cv_cfg.cv_min_confidence:
                continue
            color = self._estimate_color(rgb, x, y, r)
            dets.append(Detection(
                x=float(x), y=float(y), radius=float(r),
                confidence=conf,
                color=color,
                urgency=0.5,   # unknown in pure CV mode
            ))
        return dets

    # -- helpers ------------------------------------------------------------
    def _estimate_color(self, rgb, x, y, r):
        h, w = rgb.shape[:2]
        x0, x1 = max(0, x - r), min(w, x + r)
        y0, y1 = max(0, y - r), min(h, y + r)
        if x1 <= x0 or y1 <= y0:
            return (255, 255, 255)
        patch = rgb[y0:y1, x0:x1]
        mean = patch.reshape(-1, 3).mean(axis=0)
        return tuple(int(v) for v in mean)

    def _confidence(self, rgb, x, y, r) -> float:
        """Use HSV saturation as a confidence proxy (background is dark/gray)."""
        h, w = rgb.shape[:2]
        x0, x1 = max(0, x - r), min(w, x + r)
        y0, y1 = max(0, y - r), min(h, y + r)
        if x1 <= x0 or y1 <= y0:
            return 0.0
        patch = rgb[y0:y1, x0:x1]
        bgr = cv2.cvtColor(patch, cv2.COLOR_RGB2BGR)
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
        sat = hsv[..., 1].mean() / 255.0
        return float(min(1.0, max(0.0, sat)))