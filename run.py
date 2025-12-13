from __future__ import annotations

import argparse

from eval_alpr.evaluator import EvalConfig, run_evaluation


def build_args() -> EvalConfig:
    ap = argparse.ArgumentParser()

    ap.add_argument("--photos", default="photos")
    ap.add_argument("--annotations", default="annotations.xml")
    ap.add_argument("--max_images", type=int, default=100)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--sample", action="store_true")

    ap.add_argument("--detector_model", default="yolo-v9-t-384-license-plate-end2end")
    ap.add_argument("--ocr_model", default="cct-xs-v1-global-model")

    ap.add_argument("--iou_threshold", type=float, default=0.0)

    # printy/logowanie
    ap.add_argument("--verbose", action="store_true", help="Print per-image details (GT/PRED/conf/IoU)")
    ap.add_argument("--print_every", type=int, default=1, help="Print every N images (only with --verbose)")
    ap.add_argument("--mismatches_only", action="store_true", help="Print only FAIL cases (only with --verbose)")

    args = ap.parse_args()

    return EvalConfig(
        photos=args.photos,
        annotations=args.annotations,
        max_images=args.max_images,
        seed=args.seed,
        sample=args.sample,
        detector_model=args.detector_model,
        ocr_model=args.ocr_model,
        iou_threshold=args.iou_threshold,
        verbose=args.verbose,
        print_every=args.print_every,
        print_mismatches_only=args.mismatches_only,
    )


def main():
    cfg = build_args()
    run_evaluation(cfg)


if __name__ == "__main__":
    main()
