"""Day 22 lab runner: depth on a MuJoCo render, LiDAR ground + clusters, the required sweep.

    python run_all.py depth  --seed 0 [--predictor noisy|relative|file|hf] [--model ID] [--metric]
    python run_all.py ground --source synthetic --seeds 5 6 7 8 9 [--threshold 0.15 --eps 0.6]
    python run_all.py ground --source kitti --kitti-root data/kitti/training --frames 20
    python run_all.py ground --source vinfast [--vf-root ... --vf-labels ...] --sequence sequence_01 --frames 20
    python run_all.py sweep
    python run_all.py all        # depth + ground + sweep -> results.json and results/sweep.csv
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
from perc3d import camera, data, lidar, metrics, predict  # noqa: E402

SWEEP_THRESHOLDS = (0.1, 0.15, 0.2, 0.3)
SWEEP_EPS = (0.4, 0.6, 0.8)
SWEEP_SEEDS = (0, 1, 2, 3, 4)          # tuning frames
HELD_OUT_SEEDS = (5, 6, 7, 8, 9)       # report frames for the chosen setting
IOU_THRESHOLD = 0.3
MAX_RANGE = 40.0
MIN_TRUTH_POINTS = 5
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
        results = {"schema": 1, "lab": "day22-3d-perception",
                   "environment": {"python": platform.python_version(), "numpy": np.__version__},
                   "depth": depth, "ground_default_heldout": ground, "ground_tuned_heldout": tuned,
                   "sweep": sweep}
        write_json(results, args.out / "results.json")
        write_sweep_csv(rows, args.out / "results" / "sweep.csv")
        print(f"wrote {args.out / 'results.json'} and {args.out / 'results' / 'sweep.csv'} "
              f"in {time.time() - start:.1f} s")


if __name__ == "__main__":
    main()
