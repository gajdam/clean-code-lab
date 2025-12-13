from __future__ import annotations

import os
import random
import time
from dataclasses import dataclass
from typing import List, Tuple, Optional

import cv2
import numpy as np
from tqdm import tqdm

from fast_alpr import ALPR

from .annotations import GT, load_cvat_annotations
from .fastalpr_adapter import parse_fastalpr_results
from .grading import calculate_final_grade
from .utils import clamp_box_xyxy, iou_xyxy, normalize_plate


@dataclass
class EvalConfig:
    photos: str = "photos"
    annotations: str = "annotations.xml"
    max_images: int = 100
    seed: int = 42
    sample: bool = False

    detector_model: str = "yolo-v9-t-384-license-plate-end2end"
    ocr_model: str = "cct-xs-v1-global-model"
    iou_threshold: float = 0.0

    verbose: bool = False
    print_every: int = 1
    print_mismatches_only: bool = False


def _should_print(i: int, cfg: EvalConfig) -> bool:
    return (cfg.print_every > 0) and (i % cfg.print_every == 0)


def run_evaluation(cfg: EvalConfig) -> None:
    gts = load_cvat_annotations(cfg.annotations)
    if not gts:
        raise SystemExit(f"No annotations found in: {cfg.annotations}")

    all_items: List[Tuple[str, str]] = []
    for fname in gts.keys():
        path = os.path.join(cfg.photos, fname)
        if os.path.isfile(path):
            all_items.append((fname, path))

    if not all_items:
        raise SystemExit(f"No images found in {cfg.photos} matching annotations.")

    if cfg.sample:
        random.seed(cfg.seed)
        random.shuffle(all_items)
    else:
        all_items.sort(key=lambda x: x[0])

    items = all_items[: min(cfg.max_images, len(all_items))]

    print(f"Images available: {len(all_items)} | Evaluating: {len(items)}")
    print(f"Detector: {cfg.detector_model}")
    print(f"OCR:      {cfg.ocr_model}")
    # print(f"IoU threshold for correctness: {cfg.iou_threshold}")
    print(f"Verbose: {cfg.verbose} | print_every: {cfg.print_every} | mismatches_only: {cfg.print_mismatches_only}")

    alpr = ALPR(detector_model=cfg.detector_model, ocr_model=cfg.ocr_model)

    correct = 0
    total = 0
    ious: List[float] = []

    t0 = time.perf_counter()

    # for idx, (fname, img_path) in enumerate(tqdm(items, desc="FastALPR"), start=1):
    for idx, (fname, img_path) in enumerate(items, start=1):

        gt: GT = gts[fname]

        frame = cv2.imread(img_path)
        if frame is None:
            if cfg.verbose:
                print(f"[{idx:03d}] {fname} | ERROR: cannot read image")
            continue

        h, w = frame.shape[:2]
        gt_box = clamp_box_xyxy(gt.bbox_xyxy, w, h)

        res = alpr.predict(img_path)
        preds = parse_fastalpr_results(res, normalize_fn=normalize_plate)

        if not preds:
            total += 1
            ious.append(0.0)

            if cfg.verbose and _should_print(idx, cfg):
                if not cfg.print_mismatches_only:
                    print(f"[{idx:03d}] {fname} | GT={gt.plate_text} | PRED=<none> | conf=0.000 | FAIL(no det)")
            continue

        best = max(preds, key=lambda p: p.conf)

        pred_iou = 0.0
        if best.bbox_xyxy is not None:
            pred_box = clamp_box_xyxy(best.bbox_xyxy, w, h)
            pred_iou = iou_xyxy(pred_box, gt_box)
        ious.append(pred_iou)

        ok_text = (best.text == gt.plate_text)
        ok_iou = (pred_iou >= cfg.iou_threshold) if cfg.iou_threshold > 0 else True
        ok = ok_text and ok_iou

        if ok:
            correct += 1
        total += 1

        if cfg.verbose and _should_print(idx, cfg):
            if (not cfg.print_mismatches_only) or (not ok):
                status = "OK" if ok else "FAIL"
                reason = []
                if not ok_text:
                    reason.append("text")
                if not ok_iou:
                    reason.append("iou")
                reason_s = f" ({','.join(reason)})" if reason else ""
                print(
                    f"[{idx:03d}] {fname} | GT={gt.plate_text} | PRED={best.text} | "
                    f"conf={best.conf:.3f} | {status}{reason_s}"
                )

    elapsed = time.perf_counter() - t0

    acc = (correct / total * 100.0) if total > 0 else 0.0
    mean_iou = float(np.mean(ious)) if ious else 0.0
    median_iou = float(np.median(ious)) if ious else 0.0
    grade = calculate_final_grade(acc, elapsed)

    print("\n=== RESULTS ===")
    print(f"OCR accuracy: {acc:.2f}% ({correct}/{total})")
    print(f"Time: {elapsed:.3f} s for {total} images")
    # print(f"Mean IoU: {mean_iou:.3f} | Median IoU: {median_iou:.3f}")
    print(f"Final grade (per spec): {grade:.1f}")
