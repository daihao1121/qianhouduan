import argparse
import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

try:
    from sklearn.metrics import average_precision_score, matthews_corrcoef, roc_auc_score
except Exception:  # pragma: no cover
    average_precision_score = None
    matthews_corrcoef = None
    roc_auc_score = None

import integrated_inference as ii


EPS = 1e-8


@dataclass
class SampleMetrics:
    image: str
    mode: str
    f1_fixed: float
    f1_best: float
    iou_fixed: float
    auc: float
    ap: float
    mcc: float
    p_miou: float
    ari: float
    source_count_acc: float


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser("Evaluate integrated model on dataset")
    parser.add_argument("--image_dir", type=str, required=True, help="Input images directory")
    parser.add_argument("--gt_binary_dir", type=str, required=True, help="GT binary masks directory")
    parser.add_argument("--gt_multi_dir", type=str, default="", help="GT multi-source label maps directory (optional)")
    parser.add_argument("--out_csv", type=str, default="eval_results.csv", help="Per-sample csv output path")
    parser.add_argument("--out_summary_json", type=str, default="eval_summary.json", help="Summary json output path")
    parser.add_argument("--image_exts", type=str, default=".jpg,.jpeg,.png,.bmp,.tif,.tiff,.webp")
    parser.add_argument("--modes", type=str, default="integrated")
    parser.add_argument("--binary_threshold", type=float, default=0.5)
    parser.add_argument("--threshold_steps", type=int, default=99, help="For F1_best threshold scan in (0,1)")
    parser.add_argument("--sam_ckpt", type=str, default="")
    parser.add_argument("--safire_ckpt", type=str, default="")
    parser.add_argument("--profact_ckpt", type=str, default="")
    parser.add_argument("--profact_ver", type=str, default="b3", choices=["b0", "b1", "b2", "b3", "b4", "b5"])
    parser.add_argument("--device", type=str, default="cuda")
    parser.add_argument("--points_per_side", type=int, default=16)
    parser.add_argument("--points_per_batch", type=int, default=256)
    parser.add_argument("--cluster_type", type=str, default="kmeans", choices=["kmeans", "dbscan"])
    parser.add_argument("--kmeans_clusters", type=int, default=3)
    parser.add_argument("--dbscan_eps", type=float, default=0.2)
    parser.add_argument("--dbscan_min_samples", type=int, default=1)
    parser.add_argument("--bg_threshold", type=float, default=0.0)
    parser.add_argument("--postprocess_mode", type=str, default="none", choices=["none", "open", "close"])
    parser.add_argument("--postprocess_kernel", type=int, default=3)
    return parser.parse_args()


def load_label_image(path: Path) -> np.ndarray:
    data = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if data is None:
        raise FileNotFoundError(f"Cannot read label image: {path}")
    if data.ndim == 3:
        data = cv2.cvtColor(data, cv2.COLOR_BGR2GRAY)
    return data


def to_binary_mask(mask: np.ndarray) -> np.ndarray:
    return (mask > 0).astype(np.uint8)


def confusion_from_binary(pred: np.ndarray, gt: np.ndarray) -> Tuple[float, float, float, float]:
    pred = pred.astype(bool).reshape(-1)
    gt = gt.astype(bool).reshape(-1)
    tp = float(np.sum(pred & gt))
    fp = float(np.sum(pred & (~gt)))
    fn = float(np.sum((~pred) & gt))
    tn = float(np.sum((~pred) & (~gt)))
    return tp, fp, fn, tn


def f1_iou_from_binary(pred: np.ndarray, gt: np.ndarray) -> Tuple[float, float]:
    tp, fp, fn, _ = confusion_from_binary(pred, gt)
    f1 = 2 * tp / (2 * tp + fp + fn + EPS)
    iou = tp / (tp + fp + fn + EPS)
    return f1, iou


def f1_best_from_prob(prob: np.ndarray, gt: np.ndarray, steps: int) -> float:
    best = 0.0
    thresholds = np.linspace(1.0 / (steps + 1), steps / (steps + 1), steps)
    for th in thresholds:
        pred = (prob > th).astype(np.uint8)
        f1, _ = f1_iou_from_binary(pred, gt)
        if f1 > best:
            best = f1
    return best


def safe_auc_ap_mcc(prob: np.ndarray, pred: np.ndarray, gt: np.ndarray) -> Tuple[float, float, float]:
    y_true = gt.reshape(-1).astype(np.uint8)
    y_prob = prob.reshape(-1).astype(np.float32)
    y_pred = pred.reshape(-1).astype(np.uint8)

    auc = float("nan")
    ap = float("nan")
    mcc = float("nan")

    if len(np.unique(y_true)) > 1:
        if roc_auc_score is not None:
            auc = float(roc_auc_score(y_true, y_prob))
        if average_precision_score is not None:
            ap = float(average_precision_score(y_true, y_prob))
    if len(np.unique(y_true)) > 1 and len(np.unique(y_pred)) > 1 and matthews_corrcoef is not None:
        mcc = float(matthews_corrcoef(y_true, y_pred))
    return auc, ap, mcc


def mean_iou(pred_labels: np.ndarray, gt_labels: np.ndarray) -> float:
    classes = sorted(set(np.unique(pred_labels).tolist() + np.unique(gt_labels).tolist()))
    ious = []
    for c in classes:
        p = pred_labels == c
        g = gt_labels == c
        inter = np.sum(p & g)
        union = np.sum(p | g)
        if union > 0:
            ious.append(inter / (union + EPS))
    return float(np.mean(ious)) if ious else float("nan")


def remap_with_permutation(pred_labels: np.ndarray, perm: Tuple[int, ...], pred_ids: List[int]) -> np.ndarray:
    remapped = np.zeros_like(pred_labels)
    for old_id, new_id in zip(pred_ids, perm):
        remapped[pred_labels == old_id] = new_id
    return remapped


def best_perm_miou(pred_labels: np.ndarray, gt_labels: np.ndarray) -> float:
    from itertools import permutations

    pred_ids = [int(x) for x in np.unique(pred_labels) if x > 0]
    gt_ids = [int(x) for x in np.unique(gt_labels) if x > 0]
    if len(pred_ids) == 0 and len(gt_ids) == 0:
        return 1.0
    if len(gt_ids) == 0:
        return float(np.mean(pred_labels == 0))

    if len(pred_ids) == 0:
        return float(np.mean(gt_labels == 0))

    k = min(len(pred_ids), len(gt_ids))
    pred_ids = pred_ids[:k]
    gt_ids = gt_ids[:k]

    best = -1.0
    for perm in permutations(gt_ids, len(pred_ids)):
        remapped = remap_with_permutation(pred_labels, perm, pred_ids)
        score = mean_iou(remapped, gt_labels)
        if score > best:
            best = score
    return float(best)


def ari_score(pred_labels: np.ndarray, gt_labels: np.ndarray) -> float:
    try:
        from sklearn.metrics import adjusted_rand_score
    except Exception:
        return float("nan")
    return float(adjusted_rand_score(gt_labels.reshape(-1), pred_labels.reshape(-1)))


def find_gt_path(gt_dir: Path, stem: str) -> Optional[Path]:
    for ext in [".png", ".bmp", ".tif", ".tiff", ".jpg", ".jpeg", ".webp"]:
        p = gt_dir / f"{stem}{ext}"
        if p.exists():
            return p
    return None


def evaluate_one(
    image_path: Path,
    gt_bin_path: Path,
    gt_multi_path: Optional[Path],
    mode: str,
    args: argparse.Namespace,
    models: Dict[str, object],
) -> SampleMetrics:
    outputs = ii.process_image(
        image_path=str(image_path),
        safire_predictor=models["safire_predictor"],
        profact_model=models["profact_model"],
        device=models["device"],
        cluster_type=args.cluster_type,
        kmeans_clusters=args.kmeans_clusters,
        dbscan_eps=args.dbscan_eps,
        dbscan_min_samples=args.dbscan_min_samples,
        bg_threshold=args.bg_threshold,
        binary_threshold=args.binary_threshold,
        postprocess_mode=args.postprocess_mode,
        postprocess_kernel=args.postprocess_kernel,
        model_option=mode,
    )

    prob = np.clip(outputs["binary_mask"].astype(np.float32), 0.0, 1.0)
    pred_bin = (prob > args.binary_threshold).astype(np.uint8)
    gt_bin = to_binary_mask(load_label_image(gt_bin_path))
    if gt_bin.shape != pred_bin.shape:
        gt_bin = cv2.resize(gt_bin, (pred_bin.shape[1], pred_bin.shape[0]), interpolation=cv2.INTER_NEAREST)

    f1_fixed, iou_fixed = f1_iou_from_binary(pred_bin, gt_bin)
    f1_best = f1_best_from_prob(prob, gt_bin, steps=args.threshold_steps)
    auc, ap, mcc = safe_auc_ap_mcc(prob, pred_bin, gt_bin)

    pmiou = float("nan")
    ari = float("nan")
    sc_acc = float("nan")
    if gt_multi_path is not None and gt_multi_path.exists():
        gt_multi = load_label_image(gt_multi_path).astype(np.int32)
        pred_multi = outputs["merged_labels"].astype(np.int32)
        if gt_multi.shape != pred_multi.shape:
            gt_multi = cv2.resize(gt_multi, (pred_multi.shape[1], pred_multi.shape[0]), interpolation=cv2.INTER_NEAREST)
        pmiou = best_perm_miou(pred_multi, gt_multi)
        ari = ari_score(pred_multi, gt_multi)
        sc_acc = 1.0 if len(np.unique(pred_multi[pred_multi > 0])) == len(np.unique(gt_multi[gt_multi > 0])) else 0.0

    return SampleMetrics(
        image=image_path.name,
        mode=mode,
        f1_fixed=f1_fixed,
        f1_best=f1_best,
        iou_fixed=iou_fixed,
        auc=auc,
        ap=ap,
        mcc=mcc,
        p_miou=pmiou,
        ari=ari,
        source_count_acc=sc_acc,
    )


def mean_ignore_nan(values: List[float]) -> float:
    arr = np.array(values, dtype=np.float64)
    if np.all(np.isnan(arr)):
        return float("nan")
    return float(np.nanmean(arr))


def summarize(rows: List[SampleMetrics]) -> Dict[str, Dict[str, float]]:
    by_mode: Dict[str, List[SampleMetrics]] = {}
    for r in rows:
        by_mode.setdefault(r.mode, []).append(r)

    summary: Dict[str, Dict[str, float]] = {}
    for mode, items in by_mode.items():
        summary[mode] = {
            "n": float(len(items)),
            "f1_fixed": mean_ignore_nan([x.f1_fixed for x in items]),
            "f1_best": mean_ignore_nan([x.f1_best for x in items]),
            "iou_fixed": mean_ignore_nan([x.iou_fixed for x in items]),
            "auc": mean_ignore_nan([x.auc for x in items]),
            "ap": mean_ignore_nan([x.ap for x in items]),
            "mcc": mean_ignore_nan([x.mcc for x in items]),
            "p_miou": mean_ignore_nan([x.p_miou for x in items]),
            "ari": mean_ignore_nan([x.ari for x in items]),
            "source_count_acc": mean_ignore_nan([x.source_count_acc for x in items]),
        }

    return summary


def write_csv(rows: List[SampleMetrics], out_csv: Path) -> None:
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "image",
                "mode",
                "f1_fixed",
                "f1_best",
                "iou_fixed",
                "auc",
                "ap",
                "mcc",
                "p_miou",
                "ari",
                "source_count_acc",
            ],
        )
        writer.writeheader()
        for r in rows:
            writer.writerow(r.__dict__)


def main() -> None:
    args = parse_args()

    image_dir = Path(args.image_dir)
    gt_binary_dir = Path(args.gt_binary_dir)
    gt_multi_dir = Path(args.gt_multi_dir) if args.gt_multi_dir else None
    out_csv = Path(args.out_csv)
    out_summary = Path(args.out_summary_json)
    modes = [m.strip() for m in args.modes.split(",") if m.strip()]
    valid_modes = {"integrated", "profact_only", "safire_only"}
    invalid_modes = [m for m in modes if m not in valid_modes]
    if invalid_modes:
        raise ValueError(f"Invalid mode(s): {invalid_modes}. Valid modes: {sorted(valid_modes)}")
    if "integrated" not in modes:
        raise ValueError("This evaluation script is configured for integrated model evaluation. Please include 'integrated' in --modes.")
    exts = {x.strip().lower() for x in args.image_exts.split(",") if x.strip()}

    if args.sam_ckpt:
        ii.os.environ["SAM_CKPT"] = args.sam_ckpt
    if args.safire_ckpt:
        ii.os.environ["SAFIRE_CKPT"] = args.safire_ckpt
    if args.profact_ckpt:
        ii.os.environ["PROFACT_CKPT"] = args.profact_ckpt
    ii.os.environ["PROFACT_VER"] = args.profact_ver
    ii.os.environ["INFER_DEVICE"] = args.device
    ii.os.environ["SAFIRE_POINTS_PER_SIDE"] = str(args.points_per_side)
    ii.os.environ["SAFIRE_POINTS_PER_BATCH"] = str(args.points_per_batch)

    models = ii._ensure_models_loaded()

    images = sorted([p for p in image_dir.iterdir() if p.is_file() and p.suffix.lower() in exts])
    if not images:
        raise RuntimeError(f"No images found in {image_dir} with exts={sorted(exts)}")

    rows: List[SampleMetrics] = []
    skipped = []
    for img in images:
        gt_bin = find_gt_path(gt_binary_dir, img.stem)
        if gt_bin is None:
            skipped.append(img.name)
            continue
        gt_multi = find_gt_path(gt_multi_dir, img.stem) if gt_multi_dir else None
        for mode in modes:
            row = evaluate_one(img, gt_bin, gt_multi, mode, args, models)
            rows.append(row)
        print(f"[done] {img.name}")

    if not rows:
        raise RuntimeError("No valid samples evaluated. Check GT filename/stem matching.")

    write_csv(rows, out_csv)
    summary = summarize(rows)
    result = {"summary": summary, "skipped_images_without_binary_gt": skipped}
    out_summary.parent.mkdir(parents=True, exist_ok=True)
    out_summary.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Saved CSV: {out_csv.resolve()}")
    print(f"Saved summary: {out_summary.resolve()}")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
