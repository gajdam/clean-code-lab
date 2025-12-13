from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple


@dataclass
class Pred:
    text: str
    conf: float
    bbox_xyxy: Optional[Tuple[float, float, float, float]]


def _get_attr(obj, names: List[str], default=None):
    for n in names:
        if isinstance(obj, dict) and n in obj:
            return obj[n]
        if hasattr(obj, n):
            return getattr(obj, n)
    return default


def parse_fastalpr_results(result_obj, normalize_fn) -> List[Pred]:
    """
    Robust parsing across FastALPR versions.
    Tries: list OR object with .detections/.results/.plates.
    """
    candidates = []
    if isinstance(result_obj, list):
        candidates = result_obj
    else:
        candidates = (
            _get_attr(result_obj, ["detections", "results", "plates"], default=None)
            or result_obj
        )

    if candidates is None or not isinstance(candidates, (list, tuple)):
        return []

    preds: List[Pred] = []
    for det in candidates:
        text = _get_attr(det, ["text", "plate", "plate_text"], default="") or ""
        conf = _get_attr(det, ["confidence", "conf", "score"], default=0.0) or 0.0

        ocr = _get_attr(det, ["ocr", "ocr_result", "ocrResult"], default=None)
        if ocr is not None:
            text = _get_attr(ocr, ["text", "plate", "plate_text"], default=text) or text
            conf = _get_attr(ocr, ["confidence", "conf", "score"], default=conf) or conf

        bbox = _get_attr(det, ["bbox", "box", "xyxy"], default=None)
        bbox_xyxy = None

        if isinstance(bbox, dict):
            x1 = _get_attr(bbox, ["x1", "xtl", "left"], default=None)
            y1 = _get_attr(bbox, ["y1", "ytl", "top"], default=None)
            x2 = _get_attr(bbox, ["x2", "xbr", "right"], default=None)
            y2 = _get_attr(bbox, ["y2", "ybr", "bottom"], default=None)
            if all(v is not None for v in [x1, y1, x2, y2]):
                bbox_xyxy = (float(x1), float(y1), float(x2), float(y2))
        elif isinstance(bbox, (list, tuple)) and len(bbox) == 4:
            bbox_xyxy = tuple(map(float, bbox))  # type: ignore

        preds.append(Pred(text=normalize_fn(text), conf=float(conf), bbox_xyxy=bbox_xyxy))

    return preds
