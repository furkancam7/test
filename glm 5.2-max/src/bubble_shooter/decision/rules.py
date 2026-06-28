"""Simple rule-based filtering prior to scoring."""
from typing import List

from ..perception.types import Detection


def filter_detections(dets: List[Detection], config) -> List[Detection]:
    out: List[Detection] = []
    min_conf = config.detector.cv_min_confidence
    for d in dets:
        if d.confidence < min_conf:
            continue
        if d.radius < 2.0:
            continue
        out.append(d)
    return out