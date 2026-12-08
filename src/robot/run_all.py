"""Day 22 lab runner: depth on a MuJoCo render, LiDAR ground + clusters, the required sweep.

    python run_all.py depth  --seed 0 [--predictor noisy|relative|file|hf] [--model ID] [--metric]
    python run_all.py ground --source synthetic --seeds 5 6 7 8 9 [--threshold 0.15 --eps 0.6]
    python run_all.py ground --source kitti --kitti-root data/kitti/training --frames 20
    python run_all.py ground --source vinfast [--vf-root ... --vf-labels ...] --sequence sequence_01 --frames 20
    python run_all.py sweep
    python run_all.py sparse     # scale alignment from sparse LiDAR-like points, 3 densities
    python run_all.py stereo     # SGBM on a rendered stereo pair: tune on seeds 0-4, report 5-9
    python run_all.py tum [--predictor hf]   # real TUM RGB-D frames: sparse depth -> dense depth
    python run_all.py all        # everything -> results.json and results/*.csv
The default path needs no download and no network.
"""
import argparse
import csv
import json
import math
import os
import platform
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from perc3d import camera, data, lidar, metrics, predict, stereo, tum  # noqa: E402

SWEEP_THRESHOLDS = (0.1, 0.15, 0.2, 0.3)
SWEEP_EPS = (0.4, 0.6, 0.8)
SWEEP_SEEDS = (0, 1, 2, 3, 4)          # tuning frames
HELD_OUT_SEEDS = (5, 6, 7, 8, 9)       # report frames for the chosen setting
IOU_THRESHOLD = 0.3
MAX_RANGE = 40.0
MIN_TRUTH_POINTS = 5
SPARSE_ROW_STEPS = (6, 12, 24)       # every 6th/12th/24th row, every 2nd column: ~8 / 4 / 2 % of pixels
SPARSE_FIELDS = ("predictor", "align", "row_step", "seed", "anchor_pixels", "abs_rel", "delta1",
                 "xyz_median_m", "xyz_p95_m")
STEREO_NUM_DISPARITIES = (16, 32, 48)
STEREO_BLOCK_SIZES = (3, 5, 7, 9)
STEREO_MIN_COVERAGE = 0.8
STEREO_FIELDS = ("num_disparities", "block_size", "seed", "coverage", "abs_rel", "delta1",
                 "xyz_median_m", "xyz_p95_m")
TUM_FRACTIONS = (0.01, 0.05, 0.10)
TUM_METHODS = ("nearest", "linear")
TUM_FIELDS = ("frame", "fraction", "method", "pixels", "abs_rel", "rmse", "delta1", "xyz_median_m", "xyz_p95_m")
SWEEP_FIELDS = ("threshold", "eps", "seed", "points", "ground_recall", "object_points_lost",
                "low_obstacle_points_lost", "boxes",
                "truth", "tp", "fp", "fn", "precision", "recall", "mean_iou")


def rounded(value, digits=6):
    """Round floats recursively so results.json is stable and readable."""
    if isinstance(value, dict):
        return {k: rounded(v, digits) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [rounded(v, digits) for v in value]
    if isinstance(value, (float, np.floating)):
        return round(float(value), digits)
    if isinstance(value, np.integer):
        return int(value)
    return value


# ---------------------------------------------------------------- depth

def run_depth(seed=0, predictor="noisy", width=320, height=240, model=predict.DEFAULT_HF_MODEL,
              metric=False, file=None):
    rgb, depth = camera.render(camera.indoor_scene(seed), width, height)
    K = camera.intrinsics(width, height)
    points = camera.backproject(depth, K)
    again = camera.project_points(points, K, depth.shape)
    valid = np.isfinite(depth)
    out = {"seed": seed, "image": [height, width], "focal_px": float(K[0, 0]),
           "valid_pixels": int(valid.sum()), "points": int(len(points)),
           "depth_range_m": [float(np.nanmin(depth)), float(np.nanmax(depth))],
           "roundtrip_max_error_m": float(np.max(np.abs(again[valid] - depth[valid]))),
           "predictors": {}}
    runs = []
    if predictor in ("noisy", "relative"):   # the two offline predictors always run together
        runs = [("noisy", predict.noisy(depth, seed), "depth"),
                ("relative", predict.relative(depth, seed), "disparity")]
    elif predictor == "file":
        runs = [("file", predict.from_file(file, depth.shape), "depth" if metric else "disparity")]
    elif predictor == "hf":
        print(f"downloading/running {model} (only because --predictor hf was given)")
        start = time.time()
        raw = predict.huggingface(rgb, model)
        out["hf_seconds"] = time.time() - start
        runs = [(f"hf:{model}", raw, "depth" if metric else "disparity")]
    else:
        raise ValueError("unknown predictor")
    for name, pred, kind in runs:
        out["predictors"][name] = {"kind": kind, "rows": metrics.evaluate_all(pred, depth, kind)}
    # sparse "LiDAR-like" ground truth: same metric, far fewer pixels
    sparse = camera.sparse_lidar_like(depth, K)
    name, pred, kind = runs[0]
    as_depth = pred if kind == "depth" else 1 / np.clip(pred, 1e-6, None)
    out["sparse_gt"] = {"predictor": name, "pixels": int((sparse > 0).sum()),
                        "median": metrics.depth_metrics(as_depth, np.where(sparse > 0, sparse, np.nan))}
    for name, pred, kind in runs:   # metres of 3D error after the best (oracle) alignment
        aligned, _, _ = metrics.fit_scale_shift(pred, depth, kind)
        out["predictors"][name]["xyz_after_lsq"] = metrics.xyz_error(aligned, depth, K)
    return out


def print_depth(result):
    print(f"depth seed {result['seed']}: {result['valid_pixels']} valid pixels, round-trip max error "
          f"{result['roundtrip_max_error_m']:.2e} m")
    print(f"{'predictor':<24}{'align':<15}{'AbsRel':>8}{'RMSE':>8}{'d1':>7}{'scale':>9}")
    for name, entry in result["predictors"].items():
        for align, row in entry["rows"].items():
            print(f"{name[:23]:<24}{align:<15}{row['abs_rel']:8.4f}{row['rmse']:8.3f}{row['delta1']:7.3f}"
                  f"{row['scale']:9.4f}")
    s = result["sparse_gt"]
    print(f"sparse GT ({s['pixels']} px), {s['predictor']} median: AbsRel {s['median']['abs_rel']:.4f}")


# ---------------------------------------------------------------- ground

def score_frame(frame, threshold, eps, min_points, seed, ground="ransac"):
    """Detect on one frame and score it against its boxes (and point labels when known)."""
    points = frame["points"]
    result = lidar.detect(points, seed=seed, threshold=threshold, eps=eps, min_points=min_points,
                          max_range=MAX_RANGE, ground=ground)
    cropped = points[result["keep"]]
    truth = [b for b in frame["boxes"] if math.hypot(b[0], b[1]) <= MAX_RANGE
             and data.points_in_box(cropped, b).sum() >= MIN_TRUTH_POINTS]
    row = {"points": int(len(cropped)), "ground_fraction": float(result["ground"].mean()),
           "boxes": len(result["boxes"]), "truth": len(truth),
           **lidar.evaluate_boxes(result["boxes"], truth, IOU_THRESHOLD)}
    if result["plane"] is not None:
        row["plane"] = result["plane"]
    if "labels" in frame:
        is_ground = frame["labels"][result["keep"]] == data.GROUND
        row["ground_recall"] = float(result["ground"][is_ground].mean())
        row["object_points_lost"] = float(result["ground"][~is_ground].mean())
        low = frame["labels"][result["keep"]] == data.LOW
        row["low_obstacle_points_lost"] = float(result["ground"][low].mean()) if low.any() else 0.0
    return row


def summarize(rows):
    tp, fp, fn = (sum(r[k] for r in rows) for k in ("tp", "fp", "fn"))
    out = {"frames": len(rows), "tp": tp, "fp": fp, "fn": fn,
           "precision": tp / (tp + fp) if tp + fp else 0.0, "recall": tp / (tp + fn) if tp + fn else 0.0,
           "boxes_per_frame": float(np.mean([r["boxes"] for r in rows])),
           "truth_per_frame": float(np.mean([r["truth"] for r in rows]))}
    out["f1"] = 2 * out["precision"] * out["recall"] / (out["precision"] + out["recall"]) if tp else 0.0
    matched = [r["mean_iou"] for r in rows if r["tp"]]
    out["mean_iou"] = float(np.mean(matched)) if matched else 0.0
    for key in ("ground_fraction", "ground_recall", "object_points_lost", "low_obstacle_points_lost"):
        if all(key in r for r in rows):
            out[key] = float(np.mean([r[key] for r in rows]))
    return out


def load_frames(args):
    """Yield (name, frame) for the requested source. Real data comes only from CLI paths / env vars."""
    if args.source == "synthetic":
        for seed in args.seeds:
            yield f"seed{seed}", data.synthetic_frame(seed)
    elif args.source == "kitti":
        if not args.kitti_root:
            raise SystemExit("--source kitti needs --kitti-root <KITTI object training folder>")
        for stem in data.kitti_frames(args.kitti_root, args.frames):
            yield stem, data.read_kitti(args.kitti_root, stem)
    elif args.source == "vinfast":
        root = args.vf_root or os.environ.get("VF_ROOT")
        labels = args.vf_labels or os.environ.get("VF_LABELS")
        if not root or not labels:
            raise SystemExit("--source vinfast needs --vf-root/--vf-labels or VF_ROOT/VF_LABELS")
        sequences = args.sequence or sorted(p.name for p in Path(root).iterdir() if (p / "lidar").is_dir())
        for sequence in sequences:
            total = len(data.vinfast_frames(root, sequence))
            for index in np.linspace(0, total - 1, min(args.frames, total)).astype(int):
                yield f"{sequence}#{index}", data.read_vinfast(root, labels, sequence, int(index))
    else:
        raise SystemExit("unknown source")


def run_ground(args):
    rows, names = [], []
    for name, frame in load_frames(args):
        seed = frame.get("seed", 0)
        rows.append(score_frame(frame, args.threshold, args.eps, args.min_points, seed, args.ground))
        names.append(name)
    out = {"source": args.source, "ground": args.ground,
           "settings": {"threshold": args.threshold, "eps": args.eps, "min_points": args.min_points,
                        "iou_threshold": IOU_THRESHOLD, "max_range_m": MAX_RANGE,
                        "min_truth_points": MIN_TRUTH_POINTS},
           "summary": summarize(rows)}
    if args.source == "synthetic":
        out["settings"]["seeds"] = list(args.seeds)
    if args.source != "vinfast":   # NDA data: aggregate numbers only, no per-frame records
        out["frames"] = [{"frame": n, **r} for n, r in zip(names, rows)]
    return out


def print_ground(result):
    s = result["summary"]
    extra = (f", ground recall {s['ground_recall']:.3f}, object points lost {s['object_points_lost']:.3f}, "
             f"low obstacle points lost {s['low_obstacle_points_lost']:.3f}"
             if "ground_recall" in s else "")
    print(f"ground {result['source']} ({result['ground']}, {s['frames']} frames, "
          f"threshold {result['settings']['threshold']}, eps {result['settings']['eps']}): "
          f"P {s['precision']:.3f} R {s['recall']:.3f} F1 {s['f1']:.3f} mean IoU {s['mean_iou']:.3f}, "
          f"{s['boxes_per_frame']:.1f} boxes/frame vs {s['truth_per_frame']:.1f} truth{extra}")


# ---------------------------------------------------------------- sweep

def run_sweep(seeds=SWEEP_SEEDS, min_points=5):
    frames = {seed: data.synthetic_frame(seed) for seed in seeds}
    rows = []
    for threshold in SWEEP_THRESHOLDS:
        for eps in SWEEP_EPS:
            for seed in seeds:
                r = score_frame(frames[seed], threshold, eps, min_points, seed)
                rows.append({"threshold": threshold, "eps": eps, "seed": seed,
                             **{k: r[k] for k in SWEEP_FIELDS[3:]}})
    table = []
    for threshold in SWEEP_THRESHOLDS:
        for eps in SWEEP_EPS:
            s = summarize([r for r in rows
                           if r["threshold"] == threshold and r["eps"] == eps])
            table.append({"threshold": threshold, "eps": eps, **{k: s[k] for k in (
                "precision", "recall", "f1", "mean_iou", "ground_recall", "object_points_lost",
                "low_obstacle_points_lost", "boxes_per_frame")}})
    best = max(table, key=lambda r: (round(r["f1"], 9), -r["object_points_lost"]))
    return rows, {"seeds": list(seeds), "rows": len(rows), "table": table,
                  "best_on_tuning_seeds": best,
                  "note": "best is chosen on the tuning seeds; report the held-out seeds for an honest number"}


def write_sweep_csv(rows, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=SWEEP_FIELDS, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: (f"{row[k]:.6f}" if isinstance(row[k], float) else row[k]) for k in SWEEP_FIELDS})


def print_sweep(summary):
    print(f"sweep on seeds {summary['seeds']} ({summary['rows']} rows)")
    print(f"{'thr':>5}{'eps':>5}{'P':>7}{'R':>7}{'F1':>7}{'IoU':>7}{'g_rec':>7}{'lost':>7}{'low':>7}{'boxes':>7}")
    for r in summary["table"]:
        print(f"{r['threshold']:5.2f}{r['eps']:5.1f}{r['precision']:7.3f}{r['recall']:7.3f}{r['f1']:7.3f}"
              f"{r['mean_iou']:7.3f}{r['ground_recall']:7.3f}{r['object_points_lost']:7.3f}"
              f"{r['low_obstacle_points_lost']:7.3f}{r['boxes_per_frame']:7.1f}")
    b = summary["best_on_tuning_seeds"]
    print(f"best F1 on tuning seeds: threshold {b['threshold']}, eps {b['eps']} (F1 {b['f1']:.3f})")


# ---------------------------------------------------------------- sparse alignment

def run_sparse(seeds=SWEEP_SEEDS, width=320, height=240):
    """Fit scale/shift on sparse LiDAR-like pixels only, score on every dense GT pixel.

    'gt_dense' is the oracle (fit on all GT pixels), impossible on a real robot; 'sparse' uses only
    the pixels a LiDAR would hit. Same fit_scale_shift (TODO 4): NaN GT pixels are simply ignored.
    """
    K = camera.intrinsics(width, height)
    rows = []
    for seed in seeds:
        _, depth = camera.render(camera.indoor_scene(seed), width, height)
        for name, pred, kind in (("noisy", predict.noisy(depth, seed), "depth"),
                                 ("relative", predict.relative(depth, seed), "disparity")):
            anchors = [("gt_dense", 0, depth)]
            for step in SPARSE_ROW_STEPS:
                sparse = camera.sparse_lidar_like(depth, K, row_step=step, col_step=2)
                anchors.append(("sparse", step, np.where(sparse > 0, sparse, np.nan)))
            for align, step, target in anchors:
                aligned, _, _ = metrics.fit_scale_shift(pred, target, kind)
                m = metrics.depth_metrics(aligned, depth, median_scaling=False)
                x = metrics.xyz_error(aligned, depth, K)
                rows.append({"predictor": name, "align": align, "row_step": step, "seed": seed,
                             "anchor_pixels": int(metrics.valid_mask(target).sum()),
                             "abs_rel": m["abs_rel"], "delta1": m["delta1"],
                             "xyz_median_m": x["xyz_median_m"], "xyz_p95_m": x["xyz_p95_m"]})
    table = []
    for name in ("noisy", "relative"):
        for align, step in [("gt_dense", 0)] + [("sparse", s) for s in SPARSE_ROW_STEPS]:
            sel = [r for r in rows if r["predictor"] == name and r["align"] == align and r["row_step"] == step]
            table.append({"predictor": name, "align": align, "row_step": step,
                          "anchor_fraction": float(np.mean([r["anchor_pixels"] for r in sel]) / (width * height)),
                          **{k: float(np.mean([r[k] for r in sel]))
                             for k in ("abs_rel", "delta1", "xyz_median_m", "xyz_p95_m")}})
    return rows, {"seeds": list(seeds), "rows": len(rows), "table": table}


def print_sparse(summary):
    print(f"sparse alignment on seeds {summary['seeds']} ({summary['rows']} rows)")
    print(f"{'predictor':<10}{'align':<10}{'rows':>5}{'anchor%':>9}{'AbsRel':>8}{'d1':>7}{'xyz50':>7}{'xyz95':>7}")
    for r in summary["table"]:
        print(f"{r['predictor']:<10}{r['align']:<10}{r['row_step']:>5}{100 * r['anchor_fraction']:9.2f}"
              f"{r['abs_rel']:8.4f}{r['delta1']:7.3f}{r['xyz_median_m']:7.3f}{r['xyz_p95_m']:7.3f}")


# ---------------------------------------------------------------- stereo SGBM

def stereo_frame(seed, width=320, height=240, texture=True):
    scene = camera.indoor_scene(seed)
    left, depth = camera.render(scene, width, height, texture=texture)
    right, _ = camera.render(scene, width, height, baseline=stereo.BASELINE, texture=texture)
    return left, right, depth


def score_stereo(left, right, depth, K, num_disparities, block_size):
    z = stereo.disparity_to_depth(stereo.sgbm(left, right, num_disparities, block_size), K[0, 0])
    scored = np.where(np.isfinite(z), depth, np.nan)       # score only where SGBM gave a depth
    m = metrics.depth_metrics(np.where(np.isfinite(z), z, 1.0), scored, median_scaling=False)
    x = metrics.xyz_error(z, depth, K)
    return {"coverage": float(np.isfinite(scored).sum() / np.isfinite(depth).sum()),
            "abs_rel": m["abs_rel"], "delta1": m["delta1"],
            "xyz_median_m": x["xyz_median_m"], "xyz_p95_m": x["xyz_p95_m"]}


def run_stereo(width=320, height=240):
    K = camera.intrinsics(width, height)
    frames = {seed: stereo_frame(seed, width, height) for seed in SWEEP_SEEDS + HELD_OUT_SEEDS}
    rows = []
    for nd in STEREO_NUM_DISPARITIES:
        for bs in STEREO_BLOCK_SIZES:
            for seed in SWEEP_SEEDS:
                rows.append({"num_disparities": nd, "block_size": bs, "seed": seed,
                             **score_stereo(*frames[seed], K, nd, bs)})
    table = []
    for nd in STEREO_NUM_DISPARITIES:
        for bs in STEREO_BLOCK_SIZES:
            sel = [r for r in rows if r["num_disparities"] == nd and r["block_size"] == bs]
            table.append({"num_disparities": nd, "block_size": bs,
                          **{k: float(np.mean([r[k] for r in sel])) for k in STEREO_FIELDS[3:]}})
    eligible = [r for r in table if r["coverage"] >= STEREO_MIN_COVERAGE] or table
    best = min(eligible, key=lambda r: (round(r["xyz_p95_m"], 9), r["abs_rel"]))
    held = [score_stereo(*frames[s], K, best["num_disparities"], best["block_size"]) for s in HELD_OUT_SEEDS]
    flat = [score_stereo(*stereo_frame(s, width, height, texture=False), K,
                         best["num_disparities"], best["block_size"]) for s in HELD_OUT_SEEDS]
    mean = lambda rs: {k: float(np.mean([r[k] for r in rs])) for k in STEREO_FIELDS[3:]}  # noqa: E731
    max_d = best["num_disparities"]
    return rows, {"baseline_m": stereo.BASELINE, "focal_px": float(K[0, 0]),
                  "min_depth_for_best_m": float(K[0, 0] * stereo.BASELINE / max_d),
                  "tuning_seeds": list(SWEEP_SEEDS), "held_out_seeds": list(HELD_OUT_SEEDS),
                  "rows": len(rows), "table": table,
                  "selection": f"lowest xyz_p95_m with coverage >= {STEREO_MIN_COVERAGE} on tuning seeds",
                  "best_on_tuning_seeds": best, "best_heldout": mean(held),
                  "flat_colour_heldout": mean(flat)}


def print_stereo(summary):
    print(f"stereo SGBM, baseline {summary['baseline_m']} m, f {summary['focal_px']:.1f} px "
          f"({summary['rows']} rows)")
    print(f"{'numD':>5}{'block':>6}{'cover':>7}{'AbsRel':>8}{'d1':>7}{'xyz50':>7}{'xyz95':>7}")
    for r in summary["table"]:
        print(f"{r['num_disparities']:5d}{r['block_size']:6d}{r['coverage']:7.3f}{r['abs_rel']:8.4f}"
              f"{r['delta1']:7.3f}{r['xyz_median_m']:7.3f}{r['xyz_p95_m']:7.3f}")
    b, h, f = summary["best_on_tuning_seeds"], summary["best_heldout"], summary["flat_colour_heldout"]
    print(f"best on tuning seeds: numDisparities {b['num_disparities']}, block {b['block_size']}; held-out "
          f"AbsRel {h['abs_rel']:.4f}, xyz p95 {h['xyz_p95_m']:.3f} m, coverage {h['coverage']:.3f}; "
          f"flat colours: coverage {f['coverage']:.3f}, xyz p95 {f['xyz_p95_m']:.3f} m")


# ---------------------------------------------------------------- real TUM RGB-D frames

def run_tum(predictor=None, model=predict.DEFAULT_HF_MODEL, root=tum.ROOT):
    """Sparse depth (1/5/10 % of valid pixels) -> dense depth on real Kinect frames.

    Scored only on valid pixels that were NOT given as input (otherwise copying the input scores 0).
    With predictor='hf' a relative depth model is also aligned to the sparse samples (disparity space).
    """
    K = tum.intrinsics()
    rows = []
    entries = tum.frames(root)
    methods = TUM_METHODS + (("hf_sparse_aligned",) if predictor == "hf" else ())
    for index, entry in enumerate(entries):
        rgb, depth = tum.load(entry, root)
        raw = predict.huggingface(rgb, model) if predictor == "hf" else None
        for fraction in TUM_FRACTIONS:
            sparse = tum.sample_sparse(depth, fraction, seed=index)
            target = np.where(np.isfinite(sparse), np.nan, depth)
            for method in methods:
                if method == "hf_sparse_aligned":
                    dense, _, _ = metrics.fit_scale_shift(raw, sparse, "disparity")
                else:
                    dense = tum.interpolate(sparse, method)
                m = metrics.depth_metrics(dense, target, median_scaling=False)
                x = metrics.xyz_error(dense, target, K)
                rows.append({"frame": index, "fraction": fraction, "method": method, "pixels": m["pixels"],
                             "abs_rel": m["abs_rel"], "rmse": m["rmse"], "delta1": m["delta1"],
                             "xyz_median_m": x["xyz_median_m"], "xyz_p95_m": x["xyz_p95_m"]})
    table = []
    for fraction in TUM_FRACTIONS:
        for method in methods:
            sel = [r for r in rows if r["fraction"] == fraction and r["method"] == method]
            table.append({"fraction": fraction, "method": method,
                          **{k: float(np.mean([r[k] for r in sel])) for k in TUM_FIELDS[4:]}})
    return rows, {"dataset": "TUM RGB-D freiburg1_xyz (CC BY 4.0), half resolution",
                  "frames": len(entries), "image": list(depth.shape), "focal_px": float(K[0, 0]),
                  "rows": len(rows), "table": table}


def print_tum(summary):
    print(f"{summary['dataset']}: {summary['frames']} frames {summary['image']} ({summary['rows']} rows)")
    print(f"{'frac':>6} {'method':<18}{'AbsRel':>8}{'RMSE':>8}{'d1':>7}{'xyz50':>7}{'xyz95':>7}")
    for r in summary["table"]:
        print(f"{r['fraction']:6.2f} {r['method']:<18}{r['abs_rel']:8.4f}{r['rmse']:8.3f}{r['delta1']:7.3f}"
              f"{r['xyz_median_m']:7.3f}{r['xyz_p95_m']:7.3f}")


def write_csv(rows, fields, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: (f"{row[k]:.6f}" if isinstance(row[k], float) else row[k]) for k in fields})


# ---------------------------------------------------------------- main

def write_json(obj, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rounded(obj), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("depth")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--predictor", choices=("noisy", "relative", "file", "hf"), default="noisy")
    p.add_argument("--model", default=predict.DEFAULT_HF_MODEL, help="Hugging Face depth-estimation model id")
    p.add_argument("--metric", action="store_true", help="the model/file outputs metres, not inverse depth")
    p.add_argument("--file", help=".npy prediction for --predictor file")
    p.add_argument("--width", type=int, default=320)
    p.add_argument("--height", type=int, default=240)
    p.add_argument("--out", type=Path, default=HERE / "results" / "depth.json")
    g = sub.add_parser("ground")
    g.add_argument("--source", choices=("synthetic", "kitti", "vinfast"), default="synthetic")
    g.add_argument("--seeds", type=int, nargs="+", default=list(HELD_OUT_SEEDS))
    g.add_argument("--frames", type=int, default=20, help="frames per KITTI folder / VinFast sequence")
    g.add_argument("--threshold", type=float, default=0.15)
    g.add_argument("--eps", type=float, default=0.6)
    g.add_argument("--min-points", type=int, default=5)
    g.add_argument("--ground", choices=("ransac", "patchwork"), default="ransac")
    g.add_argument("--kitti-root")
    g.add_argument("--vf-root")
    g.add_argument("--vf-labels")
    g.add_argument("--sequence", nargs="+")
    g.add_argument("--out", type=Path)
    s = sub.add_parser("sweep")
    s.add_argument("--out", type=Path, default=HERE / "results" / "sweep.csv")
    sub.add_parser("sparse")
    sub.add_parser("stereo")
    t = sub.add_parser("tum")
    t.add_argument("--predictor", choices=("none", "hf"), default="none")
    t.add_argument("--model", default=predict.DEFAULT_HF_MODEL)
    a = sub.add_parser("all")
    a.add_argument("--out", type=Path, default=HERE, help="folder for results.json and results/sweep.csv")
    args = parser.parse_args(argv)

    if args.command == "depth":
        result = run_depth(args.seed, args.predictor, args.width, args.height, args.model, args.metric, args.file)
        print_depth(result)
        write_json(result, args.out)
    elif args.command == "ground":
        result = run_ground(args)
        print_ground(result)
        # real-data results go to runs/ (git-ignored); synthetic ones to results/
        out = args.out or (HERE / ("results" if args.source == "synthetic" else "runs") / f"ground_{args.source}.json")
        write_json(result, out)
        print(f"wrote {out}")
    elif args.command == "sweep":
        rows, summary = run_sweep()
        print_sweep(summary)
        write_sweep_csv(rows, args.out)
    elif args.command == "sparse":
        rows, summary = run_sparse()
        print_sparse(summary)
        write_csv(rows, SPARSE_FIELDS, HERE / "results" / "sparse_sweep.csv")
    elif args.command == "stereo":
        rows, summary = run_stereo()
        print_stereo(summary)
        write_csv(rows, STEREO_FIELDS, HERE / "results" / "stereo_sweep.csv")
    elif args.command == "tum":
        rows, summary = run_tum(args.predictor if args.predictor != "none" else None, args.model)
        print_tum(summary)
        name = "tum_hf.csv" if args.predictor == "hf" else "tum.csv"
        write_csv(rows, TUM_FIELDS, HERE / "results" / name)
        write_json(summary, HERE / "results" / name.replace(".csv", ".json"))
    else:
        start = time.time()
        depth = run_depth()
        print_depth(depth)
        rows, sweep = run_sweep()
        print_sweep(sweep)
        best = sweep["best_on_tuning_seeds"]
        defaults = argparse.Namespace(source="synthetic", seeds=list(HELD_OUT_SEEDS), threshold=0.15, eps=0.6,
                                      min_points=5, ground="ransac")
        ground = run_ground(defaults)
        print_ground(ground)
        tuned = run_ground(argparse.Namespace(**{**vars(defaults), "threshold": best["threshold"], "eps": best["eps"]}))
        print_ground(tuned)
        sparse_rows, sparse = run_sparse()
        print_sparse(sparse)
        stereo_rows, stereo_summary = run_stereo()
        print_stereo(stereo_summary)
        tum_rows, tum_summary = run_tum()
        print_tum(tum_summary)
        results = {"schema": 1, "lab": "day22-3d-perception",
                   "environment": {"python": platform.python_version(), "numpy": np.__version__},
                   "depth": depth, "ground_default_heldout": ground, "ground_tuned_heldout": tuned,
                   "sweep": sweep, "sparse_align": sparse, "stereo": stereo_summary, "tum": tum_summary}
        write_json(results, args.out / "results.json")
        write_sweep_csv(rows, args.out / "results" / "sweep.csv")
        write_csv(sparse_rows, SPARSE_FIELDS, args.out / "results" / "sparse_sweep.csv")
        write_csv(stereo_rows, STEREO_FIELDS, args.out / "results" / "stereo_sweep.csv")
        write_csv(tum_rows, TUM_FIELDS, args.out / "results" / "tum.csv")
        print(f"wrote {args.out / 'results.json'} and {args.out / 'results' / 'sweep.csv'} "
              f"in {time.time() - start:.1f} s")


if __name__ == "__main__":
    main()
