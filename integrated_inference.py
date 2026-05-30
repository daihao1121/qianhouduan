import argparse
import json
import os
import sys
import tempfile
import threading
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import cv2
import numpy as np
from scipy import ndimage
import torch
import torch.nn.functional as F
from PIL import Image
from torchvision import transforms


_MODEL_CACHE: Dict[str, object] = {
    "ready": False,
    "device": None,
    "safire_predictor": None,
    "profact_model": None,
}
_MODEL_LOCK = threading.Lock()


def _default_runtime_config() -> Dict[str, object]:
    workspace_root = Path(__file__).resolve().parent
    weights_root = workspace_root / "weights"

    return {
        "workspace_root": workspace_root,
        "sam_ckpt": os.getenv("SAM_CKPT", str(weights_root / "sam_vit_b_01ec64.pth")),
        "safire_ckpt": os.getenv("SAFIRE_CKPT", str(weights_root / "safire.pth")),
        "profact_ckpt": os.getenv("PROFACT_CKPT", str(weights_root / "profact_ex.pth")),
        "profact_ver": os.getenv("PROFACT_VER", "b3"),
        "device": os.getenv("INFER_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"),
        "points_per_side": int(os.getenv("SAFIRE_POINTS_PER_SIDE", "16")),
        "points_per_batch": int(os.getenv("SAFIRE_POINTS_PER_BATCH", "256")),
        "cluster_type": os.getenv("SAFIRE_CLUSTER_TYPE", "kmeans"),
        "kmeans_clusters": int(os.getenv("SAFIRE_KMEANS_CLUSTERS", "3")),
        "dbscan_eps": float(os.getenv("SAFIRE_DBSCAN_EPS", "0.2")),
        "dbscan_min_samples": int(os.getenv("SAFIRE_DBSCAN_MIN_SAMPLES", "1")),
        "bg_threshold": float(os.getenv("SAFIRE_BG_THRESHOLD", "0.0")),
        "binary_threshold": float(os.getenv("PROFACT_BINARY_THRESHOLD", "0.5")),
        "postprocess_mode": os.getenv("POSTPROCESS_MODE", "none"),
        "postprocess_kernel": int(os.getenv("POSTPROCESS_KERNEL", "3")),
        "model_option": os.getenv("MODEL_OPTION", "integrated"),
    }


def _clamp(value: float, min_value: float, max_value: float) -> float:
    return max(min_value, min(max_value, value))


def _safe_int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _safe_float(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _sanitize_runtime_params(payload: Optional[Dict[str, Any]]) -> Dict[str, object]:
    if not isinstance(payload, dict):
        return {}

    sanitized: Dict[str, object] = {}

    model_option = str(payload.get("model_option", "integrated")).lower()
    if model_option not in {"integrated", "profact_only", "safire_only"}:
        model_option = "integrated"
    sanitized["model_option"] = model_option

    postprocess_mode = str(payload.get("postprocess_mode", "none")).lower()
    if postprocess_mode not in {"none", "open", "close"}:
        postprocess_mode = "none"
    sanitized["postprocess_mode"] = postprocess_mode

    postprocess_kernel = _safe_int(payload.get("postprocess_kernel", 3), 3)
    postprocess_kernel = max(1, min(31, postprocess_kernel))
    if postprocess_kernel % 2 == 0:
        postprocess_kernel += 1
    sanitized["postprocess_kernel"] = postprocess_kernel

    binary_threshold = _safe_float(payload.get("binary_threshold", 0.5), 0.5)
    sanitized["binary_threshold"] = _clamp(binary_threshold, 0.01, 0.99)

    cluster_type = str(payload.get("cluster_type", "kmeans")).lower()
    if cluster_type not in {"kmeans", "dbscan"}:
        cluster_type = "kmeans"
    sanitized["cluster_type"] = cluster_type

    kmeans_clusters = _safe_int(payload.get("kmeans_clusters", 3), 3)
    sanitized["kmeans_clusters"] = max(2, min(12, kmeans_clusters))

    dbscan_eps = _safe_float(payload.get("dbscan_eps", 0.2), 0.2)
    sanitized["dbscan_eps"] = _clamp(dbscan_eps, 0.01, 2.0)

    dbscan_min_samples = _safe_int(payload.get("dbscan_min_samples", 1), 1)
    sanitized["dbscan_min_samples"] = max(1, min(32, dbscan_min_samples))

    bg_threshold = _safe_float(payload.get("bg_threshold", 0.0), 0.0)
    sanitized["bg_threshold"] = _clamp(bg_threshold, 0.0, 1.0)

    return sanitized


def _apply_postprocess(binary_prob: np.ndarray, mode: str, kernel_size: int) -> np.ndarray:
    if mode == "none":
        return binary_prob

    kernel_size = max(1, int(kernel_size))
    if kernel_size % 2 == 0:
        kernel_size += 1

    kernel = np.ones((kernel_size, kernel_size), dtype=np.uint8)
    binary_u8 = (np.clip(binary_prob, 0.0, 1.0) * 255.0).astype(np.uint8)

    if mode == "open":
        processed = cv2.morphologyEx(binary_u8, cv2.MORPH_OPEN, kernel)
    elif mode == "close":
        processed = cv2.morphologyEx(binary_u8, cv2.MORPH_CLOSE, kernel)
    else:
        processed = binary_u8

    return processed.astype(np.float32) / 255.0


def _ensure_models_loaded() -> Dict[str, object]:
    if _MODEL_CACHE["ready"]:
        return _MODEL_CACHE

    with _MODEL_LOCK:
        if _MODEL_CACHE["ready"]:
            return _MODEL_CACHE

        cfg = _default_runtime_config()
        _add_project_paths(Path(cfg["workspace_root"]))

        device = torch.device(str(cfg["device"]))
        safire_model = _load_safire_model(device, str(cfg["sam_ckpt"]), str(cfg["safire_ckpt"]))
        safire_predictor = _load_safire_predictor(
            safire_model,
            points_per_side=int(cfg["points_per_side"]),
            points_per_batch=int(cfg["points_per_batch"]),
        )
        profact_model = _load_profact_model(
            device,
            profact_ver=str(cfg["profact_ver"]),
            profact_ckpt=str(cfg["profact_ckpt"]),
        )

        _MODEL_CACHE.update(
            {
                "ready": True,
                "device": device,
                "safire_predictor": safire_predictor,
                "profact_model": profact_model,
            }
        )
        return _MODEL_CACHE


def _build_explanation(
    outputs: Dict[str, np.ndarray],
    *,
    binary_threshold: float,
    model_option: str,
    postprocess_mode: str,
) -> str:
    binary_mask = outputs["binary_mask"]
    merged_labels = outputs["merged_labels"]

    forged_ratio = float((binary_mask > binary_threshold).mean())
    max_confidence = float(binary_mask.max())
    mean_confidence = float(binary_mask.mean())

    unique_labels = np.unique(merged_labels)
    source_count = int(np.sum(unique_labels > 0))

    explanation = {
        "summary": "Integrated ProFact + SAFIRE inference completed.",
        "forged_area_ratio": round(forged_ratio, 6),
        "max_confidence": round(max_confidence, 6),
        "mean_confidence": round(mean_confidence, 6),
        "estimated_source_regions": source_count,
        "binary_threshold": round(float(binary_threshold), 4),
        "postprocess_mode": postprocess_mode,
        "model_option": model_option,
    }
    return json.dumps(explanation, ensure_ascii=False)


@torch.no_grad()
def predict(image_bytes: bytes, runtime_params: Optional[Dict[str, Any]] = None):
    """
    Adapter for FastAPI backend.

    Args:
        image_bytes: Raw bytes from uploaded image.

    Returns:
        mask_image: uint8 HxW image in [0, 255].
        overlay_image: uint8 HxWx3 RGB image.
        explanation_json_text: JSON string with summary stats.
    """
    if not isinstance(image_bytes, (bytes, bytearray)):
        raise TypeError("image_bytes must be bytes-like.")
    if len(image_bytes) == 0:
        raise ValueError("image_bytes is empty.")

    models = _ensure_models_loaded()
    cfg = _default_runtime_config()
    cfg.update(_sanitize_runtime_params(runtime_params))

    with Image.open(BytesIO(image_bytes)) as pil:
        original_rgb = np.array(pil.convert("RGB"), dtype=np.uint8)

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            tmp.write(image_bytes)
            tmp_path = tmp.name

        outputs = process_image(
            image_path=tmp_path,
            safire_predictor=models["safire_predictor"],
            profact_model=models["profact_model"],
            device=models["device"],
            cluster_type=str(cfg["cluster_type"]),
            kmeans_clusters=int(cfg["kmeans_clusters"]),
            dbscan_eps=float(cfg["dbscan_eps"]),
            dbscan_min_samples=int(cfg["dbscan_min_samples"]),
            bg_threshold=float(cfg["bg_threshold"]),
            binary_threshold=float(cfg["binary_threshold"]),
            postprocess_mode=str(cfg["postprocess_mode"]),
            postprocess_kernel=int(cfg["postprocess_kernel"]),
            model_option=str(cfg["model_option"]),
        )
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)

    mask_image = (np.clip(outputs["binary_mask"], 0.0, 1.0) * 255.0).astype(np.uint8)
    merged_color = outputs["merged_color"].astype(np.uint8)

    if merged_color.shape[:2] != original_rgb.shape[:2]:
        merged_color = cv2.resize(
            merged_color,
            (original_rgb.shape[1], original_rgb.shape[0]),
            interpolation=cv2.INTER_NEAREST,
        )

    # Return the pure multi-source segmentation color map for frontend display.
    overlay_image = merged_color
    explanation_json_text = _build_explanation(
        outputs,
        binary_threshold=float(cfg["binary_threshold"]),
        model_option=str(cfg["model_option"]),
        postprocess_mode=str(cfg["postprocess_mode"]),
    )

    return mask_image, overlay_image.astype(np.uint8), explanation_json_text


def _add_project_paths(workspace_root: Path) -> Tuple[Path, Path]:
    safire_root = workspace_root / "SAFIRE-main"
    profact_root = workspace_root / "ProFact-main"

    if not safire_root.exists():
        raise FileNotFoundError(f"SAFIRE path not found: {safire_root}")
    if not profact_root.exists():
        raise FileNotFoundError(f"ProFact path not found: {profact_root}")

    sys.path.insert(0, str(safire_root))
    sys.path.insert(0, str(profact_root))
    return safire_root, profact_root


def _extract_state_dict(ckpt: Dict, preferred_keys) -> Dict:
    for key in preferred_keys:
        if key in ckpt and isinstance(ckpt[key], dict):
            return ckpt[key]
    if all(isinstance(v, torch.Tensor) for v in ckpt.values()):
        return ckpt
    raise KeyError(f"Cannot find model state dict from checkpoint keys: {list(ckpt.keys())}")


def _load_safire_model(device: torch.device, sam_ckpt: str, safire_ckpt: str):
    from segment_anything import sam_model_registry
    from networks.safire_model import AdaptorSAM

    sam_model = sam_model_registry["vit_b_adaptor"](checkpoint=sam_ckpt)
    safire_model = AdaptorSAM(
        image_encoder=sam_model.image_encoder,
        mask_decoder=sam_model.mask_decoder,
        prompt_encoder=sam_model.prompt_encoder,
    ).to(device)

    if not os.path.isfile(safire_ckpt):
        raise FileNotFoundError(f"SAFIRE checkpoint not found: {safire_ckpt}")

    ckpt = torch.load(safire_ckpt, map_location=device)
    state_dict = _extract_state_dict(ckpt, preferred_keys=["model", "state_dict", "model_state_dict"])
    state_dict = {k.replace("module.", ""): v for k, v in state_dict.items()}
    safire_model.load_state_dict(state_dict, strict=True)
    safire_model.eval()
    return safire_model


def _load_safire_predictor(safire_model, points_per_side: int, points_per_batch: int):
    from networks.safire_predictor_multi import SafirePredictor

    predictor = SafirePredictor(
        safire_model,
        points_per_side=points_per_side,
        points_per_batch=points_per_batch,
        pred_iou_thresh=0.0,
        stability_score_thresh=0.0,
        box_nms_thresh=0.0,
    )
    return predictor


def _load_profact_model(device: torch.device, profact_ver: str, profact_ckpt: str):
    from model.ProFact import ProFact

    model = ProFact(ver=profact_ver, pretrained=False).to(device)

    if not os.path.isfile(profact_ckpt):
        raise FileNotFoundError(f"ProFact checkpoint not found: {profact_ckpt}")

    ckpt = torch.load(profact_ckpt, map_location=device)
    state_dict = _extract_state_dict(ckpt, preferred_keys=["model_state_dict", "state_dict", "model"])
    state_dict = {k.replace("module.", ""): v for k, v in state_dict.items()}
    model.load_state_dict(state_dict, strict=True)
    model.eval()
    return model


def _prepare_image_for_safire(image_bgr: np.ndarray, target_size: int = 1024) -> np.ndarray:
    image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    image_rgb = cv2.resize(image_rgb, (target_size, target_size), interpolation=cv2.INTER_LINEAR)
    return image_rgb.astype(np.uint8)


def _prepare_image_for_profact(image_bgr: np.ndarray, target_size: int = 1024) -> torch.Tensor:
    image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    pil = Image.fromarray(image_rgb)
    transform = transforms.Compose([
        transforms.Resize((target_size, target_size)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    return transform(pil).unsqueeze(0)


def _resize_label_map_nearest(label_map: np.ndarray, out_hw: Tuple[int, int]) -> np.ndarray:
    out_h, out_w = out_hw
    return cv2.resize(label_map, (out_w, out_h), interpolation=cv2.INTER_NEAREST)


def _resize_prob_map_linear(prob_map: np.ndarray, out_hw: Tuple[int, int]) -> np.ndarray:
    out_h, out_w = out_hw
    return cv2.resize(prob_map, (out_w, out_h), interpolation=cv2.INTER_LINEAR)


def _label_to_color_image(label_map: np.ndarray) -> np.ndarray:
    # Reuse SAFIRE paper's qualitative palette and keep 0 as black background.
    color_mapping = {
        0: (0, 0, 0),
        1: (190, 174, 212),
        2: (127, 201, 127),
        3: (253, 192, 134),
        4: (255, 255, 153),
        5: (251, 128, 114),
        6: (128, 177, 211),
        7: (179, 222, 105),
        8: (255, 255, 255),
    }

    color_img = np.zeros((label_map.shape[0], label_map.shape[1], 3), dtype=np.uint8)
    for label_id, rgb in color_mapping.items():
        color_img[label_map == label_id] = rgb
    return color_img


def merge_results(safire_labels: np.ndarray, profact_binary: np.ndarray, binary_threshold: float = 0.5) -> np.ndarray:
    """
    Fuse SAFIRE multi-source labels with ProFact binary geometry.

    - ProFact binary mask defines final geometry (inside/outside).
    - Each inside pixel inherits source ID from SAFIRE labels.
    - If an inside pixel falls outside SAFIRE original labeled region,
      use nearest-neighbor label propagation via distance_transform_edt.

    Args:
        safire_labels: HxW label map (0 is background, >0 are source IDs).
        profact_binary: HxW probability or binary mask.
        binary_threshold: threshold used when profact_binary is probability.

    Returns:
        fused_labels: HxW label map aligned to ProFact-smoothed boundary.
    """
    if safire_labels.ndim != 2:
        raise ValueError("safire_labels must be a 2D array.")
    if profact_binary.ndim != 2:
        raise ValueError("profact_binary must be a 2D array.")
    if safire_labels.shape != profact_binary.shape:
        # Align to ProFact geometry while preserving label IDs with nearest-neighbor interpolation.
        safire_labels = _resize_label_map_nearest(
            safire_labels.astype(np.int32),
            (profact_binary.shape[0], profact_binary.shape[1]),
        )

    safire_labels = safire_labels.astype(np.int32)
    profact_mask = profact_binary > binary_threshold
    safire_fg = safire_labels > 0

    fused_labels = np.zeros_like(safire_labels, dtype=np.int32)

    # Direct overlap keeps the exact SAFIRE source IDs.
    overlap = profact_mask & safire_fg
    fused_labels[overlap] = safire_labels[overlap]

    # New boundary pixels introduced by ProFact are assigned nearest SAFIRE source ID.
    need_fill = profact_mask & (~safire_fg)
    if np.any(need_fill) and np.any(safire_fg):
        # distance_transform_edt with return_indices gives nearest foreground coordinates.
        _, nearest_indices = ndimage.distance_transform_edt(~safire_fg, return_indices=True)
        nearest_y = nearest_indices[0][need_fill]
        nearest_x = nearest_indices[1][need_fill]
        fused_labels[need_fill] = safire_labels[nearest_y, nearest_x]

    # Keep outside-ProFact region as background.
    fused_labels[~profact_mask] = 0
    return fused_labels.astype(np.uint8)


@torch.no_grad()
def process_image(
    image_path: str,
    safire_predictor,
    profact_model,
    device: torch.device,
    cluster_type: str = "kmeans",
    kmeans_clusters: int = 3,
    dbscan_eps: float = 0.2,
    dbscan_min_samples: int = 1,
    bg_threshold: float = 0.0,
    binary_threshold: float = 0.5,
    postprocess_mode: str = "none",
    postprocess_kernel: int = 3,
    model_option: str = "integrated",
) -> Dict[str, np.ndarray]:
    """
    Unified per-image pipeline:
    1) SAFIRE multi-source partitioning from original image.
    2) ProFact binary localization from original image.
    3) Use ProFact geometry to refine SAFIRE label boundaries.
    """
    image_bgr = cv2.imread(image_path, cv2.IMREAD_COLOR)
    if image_bgr is None:
        raise FileNotFoundError(f"Cannot read image: {image_path}")

    h, w = image_bgr.shape[:2]

    # Step 1: SAFIRE multi-source partitioning -> label_map
    safire_input = _prepare_image_for_safire(image_bgr, target_size=1024)
    _, safire_pred, _ = safire_predictor.safire_predict(
        safire_input,
        cluster_type=cluster_type,
        kmeans_num_clusters=kmeans_clusters,
        dbscan_eps=dbscan_eps,
        dbscan_min_samples=dbscan_min_samples,
    )
    safire_pred = np.asarray(safire_pred, dtype=np.float32)  # [K, H, W]
    max_prob = safire_pred.max(axis=0)
    label_map = safire_pred.argmax(axis=0).astype(np.uint8) + 1
    if bg_threshold > 0:
        label_map[max_prob < bg_threshold] = 0
    label_map = _resize_label_map_nearest(label_map, (h, w))

    # Step 2: ProFact binary localization -> smooth probability mask
    profact_input = _prepare_image_for_profact(image_bgr, target_size=1024).to(device)
    _, detection_logits = profact_model(profact_input)
    binary_prob = torch.sigmoid(detection_logits)
    binary_prob = binary_prob.squeeze().detach().cpu().numpy().astype(np.float32)
    binary_prob = _resize_prob_map_linear(binary_prob, (h, w))
    binary_prob = _apply_postprocess(binary_prob, postprocess_mode, postprocess_kernel)

    if model_option == "profact_only":
        merged_labels = (binary_prob > binary_threshold).astype(np.uint8)
    elif model_option == "safire_only":
        merged_labels = label_map.astype(np.uint8)
    else:
        merged_labels = merge_results(label_map, binary_prob, binary_threshold=binary_threshold)

    merged_color = _label_to_color_image(merged_labels)

    return {
        "label_map": label_map,
        "binary_mask": binary_prob,
        "merged_labels": merged_labels,
        "merged_color": merged_color,
    }


@torch.no_grad()
def integrated_inference(
    image_path: str,
    safire_predictor,
    profact_model,
    device: torch.device,
    cluster_type: str = "kmeans",
    kmeans_clusters: int = 3,
    dbscan_eps: float = 0.2,
    dbscan_min_samples: int = 1,
    bg_threshold: float = 0.0,
    binary_threshold: float = 0.5,
    postprocess_mode: str = "none",
    postprocess_kernel: int = 3,
    model_option: str = "integrated",
) -> Dict[str, np.ndarray]:
    # Backward-compatible alias.
    return process_image(
        image_path=image_path,
        safire_predictor=safire_predictor,
        profact_model=profact_model,
        device=device,
        cluster_type=cluster_type,
        kmeans_clusters=kmeans_clusters,
        dbscan_eps=dbscan_eps,
        dbscan_min_samples=dbscan_min_samples,
        bg_threshold=bg_threshold,
        binary_threshold=binary_threshold,
        postprocess_mode=postprocess_mode,
        postprocess_kernel=postprocess_kernel,
        model_option=model_option,
    )


def _save_outputs(outputs: Dict[str, np.ndarray], out_dir: Path, image_stem: str) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    label_map_path = out_dir / f"{image_stem}_label_map.png"
    binary_prob_path = out_dir / f"{image_stem}_binary_prob.png"
    binary_npy_path = out_dir / f"{image_stem}_binary_prob.npy"
    merged_labels_path = out_dir / f"{image_stem}_merged_labels.png"
    merged_color_path = out_dir / f"{image_stem}_merged_color.png"

    cv2.imwrite(str(label_map_path), outputs["label_map"])

    binary_vis = (np.clip(outputs["binary_mask"], 0.0, 1.0) * 255.0).astype(np.uint8)
    cv2.imwrite(str(binary_prob_path), binary_vis)
    np.save(str(binary_npy_path), outputs["binary_mask"])
    cv2.imwrite(str(merged_labels_path), outputs["merged_labels"])
    cv2.imwrite(str(merged_color_path), cv2.cvtColor(outputs["merged_color"], cv2.COLOR_RGB2BGR))


def parse_args():
    parser = argparse.ArgumentParser(description="Integrated SAFIRE + ProFact inference for a single image")
    parser.add_argument("--image", type=str, required=True, help="Input image path")

    # SAFIRE-related weights
    parser.add_argument("--sam_ckpt", type=str, required=True, help="Path to SAM vit_b checkpoint (.pth)")
    parser.add_argument("--safire_ckpt", type=str, required=True, help="Path to SAFIRE checkpoint (.pth)")

    # ProFact-related weights
    parser.add_argument("--profact_ckpt", type=str, required=True, help="Path to ProFact checkpoint (.pth)")
    parser.add_argument("--profact_ver", type=str, default="b3", choices=["b0", "b1", "b2", "b3", "b4", "b5"])

    parser.add_argument("--device", type=str, default="cuda" if torch.cuda.is_available() else "cpu")
    parser.add_argument("--points_per_side", type=int, default=16)
    parser.add_argument("--points_per_batch", type=int, default=256)
    parser.add_argument("--cluster_type", type=str, default="kmeans", choices=["kmeans", "dbscan"])
    parser.add_argument("--kmeans_clusters", type=int, default=3)
    parser.add_argument("--dbscan_eps", type=float, default=0.2)
    parser.add_argument("--dbscan_min_samples", type=int, default=1)
    parser.add_argument("--bg_threshold", type=float, default=0.0, help="Pixels below this max prob are set to label 0")
    parser.add_argument("--binary_threshold", type=float, default=0.5)
    parser.add_argument("--postprocess_mode", type=str, default="none", choices=["none", "open", "close"])
    parser.add_argument("--postprocess_kernel", type=int, default=3)
    parser.add_argument("--model_option", type=str, default="integrated", choices=["integrated", "profact_only", "safire_only"])
    parser.add_argument("--out_dir", type=str, default="outputs", help="Directory for saved outputs")
    return parser.parse_args()


def main():
    args = parse_args()
    workspace_root = Path(__file__).resolve().parent
    _add_project_paths(workspace_root)

    device = torch.device(args.device)

    safire_model = _load_safire_model(device, args.sam_ckpt, args.safire_ckpt)
    safire_predictor = _load_safire_predictor(safire_model, args.points_per_side, args.points_per_batch)
    profact_model = _load_profact_model(device, args.profact_ver, args.profact_ckpt)

    outputs = process_image(
        image_path=args.image,
        safire_predictor=safire_predictor,
        profact_model=profact_model,
        device=device,
        cluster_type=args.cluster_type,
        kmeans_clusters=args.kmeans_clusters,
        dbscan_eps=args.dbscan_eps,
        dbscan_min_samples=args.dbscan_min_samples,
        bg_threshold=args.bg_threshold,
        binary_threshold=args.binary_threshold,
        postprocess_mode=args.postprocess_mode,
        postprocess_kernel=args.postprocess_kernel,
        model_option=args.model_option,
    )

    image_stem = Path(args.image).stem
    _save_outputs(outputs, Path(args.out_dir), image_stem)

    print(f"label_map shape: {outputs['label_map'].shape}, dtype: {outputs['label_map'].dtype}")
    print(f"binary_mask shape: {outputs['binary_mask'].shape}, dtype: {outputs['binary_mask'].dtype}")
    print(f"Saved outputs to: {Path(args.out_dir).resolve()}")


if __name__ == "__main__":
    main()
