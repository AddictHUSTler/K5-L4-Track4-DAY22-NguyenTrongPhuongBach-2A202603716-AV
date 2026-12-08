"""Day 22 · LiDAR perception lab: run the pipeline, the sweep, the fault test and the viewer helper.

    python run_all.py all                       # required experiments, writes results.json and the required CSVs
    python run_all.py pipeline --seed 0 --setting hard --cluster dbscan
    python run_all.py sweep
    python run_all.py select                    # best F1 on seeds 0-2 from results/sweep.csv, reported on seeds 3-4
    python run_all.py faults
    python run_all.py extrinsic                 # LiDAR-to-camera calibration error -> results/extrinsic.csv
    python run_all.py fusion                    # late camera/LiDAR fusion (needs TODO 8) -> results/fusion.csv
    python run_all.py latency                   # mean / p50 / p95 ms per frame, grid vs DBSCAN
    python run_all.py reliability               # bonus C flag, tuned on seeds 0-2, reported on 3-4
    python run_all.py viewer                    # writes a synthetic folder under runs/ for viewer/realdata.html
    python run_all.py pipeline --seq /path/to/sequence_01 [--labels /path/to/labels/sequence_01]

Real data (``--seq <path>``) is read only; the summary goes to runs/ (git-ignored), never to results.json.
No network, no downloads. Every random choice has an explicit seed.
"""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import platform
import sys
import time

import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from lidarlab import data as D  # noqa: E402
from lidarlab.diagnose import FN_STAGES, FP_KINDS, diagnose_frame  # noqa: E402
from lidarlab.faults import EXTRINSIC_LEVELS, apply_fault, extrinsic_delta  # noqa: E402
from lidarlab.fusion import MISS_RATE, PIXEL_SIGMA, DEFAULT_IOU_THR, box_2d, camera_detections, fuse, iou_2d  # noqa: E402
from lidarlab.project import default_camera, project_points  # noqa: E402
from lidarlab.project import box_corners  # noqa: E402
from lidarlab.ground import ransac_ground  # noqa: E402
from lidarlab.perception import PIPELINE_DEFAULTS, evaluate_detections, run_pipeline, visible_labels  # noqa: E402

RESULTS = os.path.join(ROOT, "results.json")
SWEEP_CSV = os.path.join(ROOT, "results", "sweep.csv")
EXTRINSIC_CSV = os.path.join(ROOT, "results", "extrinsic.csv")
FUSION_CSV = os.path.join(ROOT, "results", "fusion.csv")
RELIABILITY_CSV = os.path.join(ROOT, "results", "reliability.csv")
FRAMES = 6                       # frames per synthetic sequence
MIN_POINTS = 5                   # a label counts only if >= 5 LiDAR points fall inside it
MAX_DISTS = (0.5, 1.0, 2.0, 4.0)  # nuScenes-style centre-distance thresholds (m)
EVAL_RANGE = PIPELINE_DEFAULTS["max_range"]  # score only labels/detections inside the 50 m crop (nuScenes: 50 m for cars)
SEEDS = (0, 1, 2, 3, 4)
DEV_SEEDS, HELD_SEEDS = (0, 1, 2), (3, 4)  # choose a config on dev seeds, report it on held-out seeds
SETTINGS = ("easy", "hard")
GROUND_DISTS = (0.08, 0.15, 0.30)
CLUSTER_DISTS = {"grid": (0.2, 0.3, 0.5), "dbscan": (0.3, 0.5, 0.8)}  # grid cell size / DBSCAN eps (m)
FAULTS = (("none", 0.0), ("noise", 0.05), ("noise", 0.10), ("noise", 0.20),
          ("dropout", 0.25), ("dropout", 0.50), ("dropout", 0.75), ("sector", 90.0))
SWEEP_FIELDS = ["setting", "seed", "cluster", "cluster_dist", "ground_dist", "frames", "n_gt", "n_det",
                "tp", "fp", "fn", "precision", "recall", "mean_iou",
                "recall_0.5", "recall_1", "recall_2", "recall_4", "ms_per_frame", "ms_p50", "ms_p95"]
EXTRINSIC_GRID = tuple((dt, yaw) for dt in (0.0, 0.1, 0.2) for yaw in (0.0, 2.0, 5.0))
EXTRINSIC_FIELDS = ["setting", "dt_m", "yaw_deg", "n_boxes", "px_median", "px_p90", "px_median_lt20m", "px_median_ge20m",
                    "mean_iou_2d", "fusion_recall_fov", "fusion_precision_fov", "cam_match_rate"]
FUSION_FIELDS = ["setting", "scope", "before_precision", "before_recall", "after_precision", "after_recall",
                 "tp_before", "fp_before", "fn_before", "tp_after", "fp_after", "fn_after"]
RELIABILITY_FIELDS = ["condition", "level", "dev_flagged", "held_flagged", "held_unreliable", "held_frames"]
CAM_SEED_BASE = 5000             # camera-detection seed = CAM_SEED_BASE + 100 * seed + frame index
RELIABILITY_K_GRID = (0.4, 0.5, 0.6, 0.7, 0.8)
DEGRADED_MARGIN = 0.9            # degraded threshold = 0.9 x the 2nd percentile of clean dev values (few dev frames)


# ----------------------------------------------------------------------------- helpers

def pipeline_opts(cluster="grid", cluster_dist=None, ground_dist=0.15, h_min=0.25, box="lshape", ground="ransac",
                  ground_iters=None):
    """Options for run_pipeline from the CLI-level knobs."""
    o = {"cluster": cluster, "h_min": float(h_min), "box_fit": box, "ground_method": ground,
         "ground": dict(PIPELINE_DEFAULTS["ground"], dist=float(ground_dist))}
    if ground_iters is not None:
        o["ground"]["iters"] = int(ground_iters)
    if cluster_dist is not None:
        if cluster == "grid":
            o["grid"] = dict(PIPELINE_DEFAULTS["grid"], cell=float(cluster_dist))
        else:
            o["dbscan"] = dict(PIPELINE_DEFAULTS["dbscan"], eps=float(cluster_dist))
    return o


def score(frames, results, max_dist=2.0):
    """Sum TP/FP/FN over frames; precision, recall, mean IoU of the matches."""
    tp = fp = fn = 0
    iou_sum = 0.0
    for f, r in zip(frames, results):
        vis, _ = visible_labels(f["xyz"], f["labels"], MIN_POINTS)
        e = evaluate_detections(r["detections"], vis, max_dist=max_dist, max_range=EVAL_RANGE)
        tp, fp, fn = tp + len(e["tp"]), fp + len(e["fp"]), fn + len(e["fn"])
        iou_sum += sum(m["iou"] for m in e["tp"])
    return {"tp": tp, "fp": fp, "fn": fn,
            "precision": tp / (tp + fp) if tp + fp else 0.0,
            "recall": tp / (tp + fn) if tp + fn else 0.0,
            "mean_iou": iou_sum / tp if tp else 0.0}


def r6(x):
    return float(round(float(x), 6))


def write_csv(path, fields, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def load_results():
    if os.path.exists(RESULTS):
        with open(RESULTS, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_results(res):
    res["meta"] = {"python": platform.python_version(), "numpy": np.__version__, "frames_per_sequence": FRAMES, "ground_ransac": dict(PIPELINE_DEFAULTS["ground"]),
                   "min_label_points": MIN_POINTS, "eval_range_m": EVAL_RANGE, "max_dists": list(MAX_DISTS), "seeds": list(SEEDS),
                   "settings": {k: D.SETTINGS[k] for k in SETTINGS}}
    with open(RESULTS, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)


def frames_for(seq, seed, setting, frames, labels=None):
    if seq == "synthetic":
        return D.synthetic_frames(seed, setting, frames)
    return D.load_real(seq, labels=labels, max_frames=frames)


# ----------------------------------------------------------------------------- commands

def run_pipeline_cmd(seq="synthetic", seed=0, setting="easy", cluster="grid", cluster_dist=None, ground_dist=0.15,
                     h_min=0.25, box="lshape", ground="ransac", frames=FRAMES, labels=None, verbose=True,
                     ground_iters=None):
    """One pipeline run with per-frame stage counts/times and the FN/FP diagnosis."""
    F = frames_for(seq, seed, setting, frames, labels)
    opts = pipeline_opts(cluster, cluster_dist, ground_dist, h_min, box, ground, ground_iters)
    R = [run_pipeline(f["xyz"], **opts) for f in F]
    per_frame, fn_st, fp_k = [], {k: 0 for k in FN_STAGES}, {k: 0 for k in FP_KINDS}
    scored_frames, scored_results = [], []
    for f, r in zip(F, R):
        pf = {"index": f["index"], "n_gt": None, "tp": None, "fp": None, "fn": None,
              "stages": [{"name": s["name"], "count": s["count"], "ms": round(s["ms"], 3)} for s in r["stages"]]}
        if f.get("has_labels", True):
            scored_frames.append(f)
            scored_results.append(r)
            vis, _ = visible_labels(f["xyz"], f["labels"], MIN_POINTS)
            e = evaluate_detections(r["detections"], vis, max_range=EVAL_RANGE)
            dg = diagnose_frame(f["xyz"], r, e, vis, all_labels=f["labels"])
            for k, v in dg["fn"].items():
                fn_st[k] += v
            for k, v in dg["fp"].items():
                fp_k[k] += v
            pf.update(n_gt=len(vis), tp=len(e["tp"]), fp=len(e["fp"]), fn=len(e["fn"]))
        per_frame.append(pf)
    summ, failures = None, None
    if scored_frames:
        summ = {k: r6(v) if isinstance(v, float) else v for k, v in score(scored_frames, scored_results).items()}
        summ.update({f"recall_{d:g}": r6(score(scored_frames, scored_results, d)["recall"]) for d in MAX_DISTS})
        failures = {"fn_by_stage": fn_st, "fp_by_kind": fp_k}
    stage_ms = {}
    for pf in per_frame:
        for s in pf["stages"]:
            stage_ms[s["name"]] = stage_ms.get(s["name"], 0.0) + s["ms"] / len(per_frame)
    out = {"config": {"seq": "synthetic" if seq == "synthetic" else "real", "seed": seed, "setting": setting, "cluster": cluster,
                      "cluster_dist": cluster_dist, "ground_dist": ground_dist, "h_min": h_min, "box": box, "ground": ground,
                      "ground_iters": opts["ground"]["iters"],
                      "frames": len(F)},
           "summary": summ, "failures": failures,
           "stage_ms_mean": {k: round(v, 3) for k, v in stage_ms.items()},
           "per_frame": per_frame}
    if seq != "synthetic":
        out["label_coverage"] = {"labeled_frames": len(scored_frames), "total_frames": len(F)}
        out["detections"] = sum(len(r["detections"]) for r in R)
    if verbose:
        print(f"[pipeline] {out['config']['seq']} seed={seed} {setting} {cluster} box={box} ground={ground}")
        if seq != "synthetic":
            print(f"           Frames with labels: {len(scored_frames)}/{len(F)}; detections: {out['detections']}")
        if summ:
            print(f"           P={summ['precision']:.3f} R={summ['recall']:.3f} mIoU={summ['mean_iou']:.3f} "
                  f"(TP {summ['tp']}, FP {summ['fp']}, FN {summ['fn']})")
            print(f"           FN by stage {fn_st}; FP by kind {fp_k}")
        else:
            print("           P/R/mIoU and TP/FP/FN: N/A (no labeled frames)")
        print("           mean ms/stage " + ", ".join(f"{k} {v:.1f}" for k, v in out["stage_ms_mean"].items()))
    return out


def iter_sweep(verbose=False):
    """Yield one row per configuration without writing result files."""
    for setting in SETTINGS:
        count = 0
        for seed in SEEDS:
            F = D.synthetic_frames(seed, setting, FRAMES)
            for gd in GROUND_DISTS:
                grounds = [ransac_ground(f["xyz"], **dict(PIPELINE_DEFAULTS["ground"], dist=gd)) for f in F]
                for cluster, dists in CLUSTER_DISTS.items():
                    for cd in dists:
                        opts = pipeline_opts(cluster, cd, gd)
                        R, times = [], []
                        for f, g in zip(F, grounds):
                            t0 = time.perf_counter()
                            R.append(run_pipeline(f["xyz"], ground_result=g, **opts))
                            times.append((time.perf_counter() - t0) * 1000)
                        ms = float(np.mean(times))
                        s = score(F, R)
                        n_gt = s["tp"] + s["fn"]
                        row = {"setting": setting, "seed": seed, "cluster": cluster, "cluster_dist": cd, "ground_dist": gd,
                               "frames": len(F), "n_gt": n_gt, "n_det": s["tp"] + s["fp"], "tp": s["tp"], "fp": s["fp"], "fn": s["fn"],
                               "precision": r6(s["precision"]), "recall": r6(s["recall"]), "mean_iou": r6(s["mean_iou"])}
                        for d in MAX_DISTS:
                            row[f"recall_{d:g}"] = r6(score(F, R, d)["recall"]) if d != 2.0 else row["recall"]
                        row["ms_per_frame"] = round(ms, 2)
                        row["ms_p50"] = round(float(np.percentile(times, 50)), 2)
                        row["ms_p95"] = round(float(np.percentile(times, 95)), 2)
                        count += 1
                        yield row
        if verbose:
            print(f"[sweep] {setting}: {count} rows")


def run_sweep(verbose=True):
    """Run the full grid and save the sweep CSV."""
    rows = list(iter_sweep(verbose))
    write_csv(SWEEP_CSV, SWEEP_FIELDS, rows)
    return rows, sweep_summary(rows)


def sweep_summary(rows):
    """Mean over seeds per (setting, cluster, cluster_dist, ground_dist) and the best recall config per setting."""
    groups = {}
    for r in rows:
        groups.setdefault((r["setting"], r["cluster"], r["cluster_dist"], r["ground_dist"]), []).append(r)
    table = []
    for (st, cl, cd, gd), rs in sorted(groups.items()):
        table.append({"setting": st, "cluster": cl, "cluster_dist": cd, "ground_dist": gd,
                      "precision": r6(np.mean([r["precision"] for r in rs])), "recall": r6(np.mean([r["recall"] for r in rs])),
                      "mean_iou": r6(np.mean([r["mean_iou"] for r in rs])),
                      "recall_0.5": r6(np.mean([r["recall_0.5"] for r in rs])), "recall_4": r6(np.mean([r["recall_4"] for r in rs])),
                      "ms_per_frame": round(float(np.mean([r["ms_per_frame"] for r in rs])), 2),
                      "ms_p50": round(float(np.mean([r["ms_p50"] for r in rs])), 2),
                      "ms_p95": round(float(np.mean([r["ms_p95"] for r in rs])), 2)})
    best = {}
    for st in SETTINGS:
        cand = [t for t in table if t["setting"] == st]
        b = max(cand, key=lambda t: (t["recall"], t["precision"]))
        best[st] = {k: b[k] for k in ("cluster", "cluster_dist", "ground_dist", "precision", "recall", "mean_iou")}
    return {"rows": len(rows), "csv": "results/sweep.csv", "mean_over_seeds": table, "best_recall": best,
            "dev_select": dev_select(rows)}


def _mean_block(rs):
    p, r = float(np.mean([x["precision"] for x in rs])), float(np.mean([x["recall"] for x in rs]))
    return {"precision": r6(p), "recall": r6(r), "f1": r6(2 * p * r / (p + r) if p + r else 0.0),
            "mean_iou": r6(np.mean([x["mean_iou"] for x in rs])),
            "ms_per_frame": round(float(np.mean([x["ms_per_frame"] for x in rs])), 2)}


def dev_select(rows, dev=DEV_SEEDS, held=HELD_SEEDS):
    """Pick the config with the best F1 (of mean P and mean R) on the dev seeds; report it on the held-out seeds."""
    out = {"dev_seeds": list(dev), "held_out_seeds": list(held)}
    for st in SETTINGS:
        groups = {}
        for r in rows:
            if r["setting"] == st:
                groups.setdefault((r["cluster"], r["cluster_dist"], r["ground_dist"]), []).append(r)
        scored = []
        for key, rs in groups.items():
            d = [r for r in rs if int(r["seed"]) in dev]
            h = [r for r in rs if int(r["seed"]) in held]
            if d and h:
                scored.append((_mean_block(d), _mean_block(h), key))
        if not scored:
            continue
        dv, hv, (cl, cd, gd) = max(scored, key=lambda t: (t[0]["f1"], t[0]["recall"]))
        out[st] = {"cluster": cl, "cluster_dist": cd, "ground_dist": gd, "dev": dv, "held_out": hv}
    return out


def print_selection(sel):
    for st in SETTINGS:
        if st in sel:
            c = sel[st]
            print(f"[select] {st}: {c['cluster']} {c['cluster_dist']} m, ground {c['ground_dist']} m | "
                  f"dev seeds {sel['dev_seeds']}: F1 {c['dev']['f1']:.3f} R {c['dev']['recall']:.3f} | "
                  f"held-out seeds {sel['held_out_seeds']}: P {c['held_out']['precision']:.3f} "
                  f"R {c['held_out']['recall']:.3f} F1 {c['held_out']['f1']:.3f} mIoU {c['held_out']['mean_iou']:.3f}")


def run_box_compare(verbose=True):
    """L-shape vs axis-aligned boxes: same clusters, compare mean IoU of matched boxes."""
    out = {}
    for setting in SETTINGS:
        acc = {"lshape": [0, 0.0], "aabb": [0, 0.0]}
        for seed in SEEDS:
            F = D.synthetic_frames(seed, setting, FRAMES)
            grounds = [ransac_ground(f["xyz"], **PIPELINE_DEFAULTS["ground"]) for f in F]
            for box in acc:
                R = [run_pipeline(f["xyz"], ground_result=g, box_fit=box) for f, g in zip(F, grounds)]
                s = score(F, R)
                acc[box][0] += s["tp"]
                acc[box][1] += s["mean_iou"] * s["tp"]
        out[setting] = {box: {"tp": n, "mean_iou": r6(t / n if n else 0.0)} for box, (n, t) in acc.items()}
        if verbose:
            print(f"[boxes] {setting}: L-shape mIoU {out[setting]['lshape']['mean_iou']:.3f} vs axis-aligned {out[setting]['aabb']['mean_iou']:.3f}")
    return out


def run_faults(verbose=True, collect=None):
    """Recall/precision under LiDAR noise, random dropout and a blocked 90-degree sector (easy, seeds 0-4).

    ``collect`` (optional list) receives per-frame reliability signals; it does not change the returned rows.
    """
    rows = []
    cam = default_camera() if collect is not None else None
    base = None
    for kind, level in FAULTS:
        tot = {"tp": 0, "fp": 0, "fn": 0, "iou": 0.0}
        for seed in SEEDS:
            F = D.synthetic_frames(seed, "easy", FRAMES)
            G = []
            for k, f in enumerate(F):
                g = dict(f)
                g["xyz"] = apply_fault(f["xyz"], kind, level, seed=1000 * seed + k)
                G.append(g)
            # labels count as visible on the CLEAN cloud: a fault that hides an object is a miss
            R = [run_pipeline(g["xyz"]) for g in G]
            for k, (f, r) in enumerate(zip(F, R)):
                vis, _ = visible_labels(f["xyz"], f["labels"], MIN_POINTS)
                e = evaluate_detections(r["detections"], vis, max_range=EVAL_RANGE)
                if collect is not None:
                    gr = ransac_ground(np.asarray(G[k]["xyz"], np.float32), **PIPELINE_DEFAULTS["ground"])
                    collect.append(dict(reliability_signals(G[k]["xyz"], r, gr, vis, cam, cam, seed, k),
                                        condition=kind, level=level, seed=seed))
                tot["tp"] += len(e["tp"])
                tot["fp"] += len(e["fp"])
                tot["fn"] += len(e["fn"])
                tot["iou"] += sum(m["iou"] for m in e["tp"])
        tp, fp, fn = tot["tp"], tot["fp"], tot["fn"]
        row = {"fault": kind, "level": level, "tp": tp, "fp": fp, "fn": fn,
               "precision": r6(tp / (tp + fp) if tp + fp else 0.0), "recall": r6(tp / (tp + fn) if tp + fn else 0.0),
               "mean_iou": r6(tot["iou"] / tp if tp else 0.0)}
        if base is None:
            base = row["recall"]
        row["recall_drop"] = r6(base - row["recall"])
        rows.append(row)
        if verbose:
            print(f"[faults] {kind:8s} {level:6g}: R={row['recall']:.3f} (drop {row['recall_drop']:+.3f}) P={row['precision']:.3f}")
    return rows



# ----------------------------------------------------------------------------- shared cache, camera, reliability helpers

def build_cache(verbose=True):
    """Default pipeline run on every (setting, seed): frames, results and RANSAC ground stats (deterministic parts reused)."""
    cache = {}
    for setting in SETTINGS:
        for seed in SEEDS:
            F = D.synthetic_frames(seed, setting, FRAMES)
            R = [run_pipeline(f["xyz"]) for f in F]
            G = [ransac_ground(np.asarray(f["xyz"], np.float32), **PIPELINE_DEFAULTS["ground"]) for f in F]
            V = [visible_labels(f["xyz"], f["labels"], MIN_POINTS)[0] for f in F]
            cache[(setting, seed)] = {"F": F, "R": R, "G": G, "V": V}
    if verbose:
        print(f"[cache] default pipeline on {len(cache)} sequences")
    return cache


def reliability_signals(xyz, r, g, vis, cam_true, cam_proj, seed, k):
    """Per-frame raw signals: point count, RANSAC inlier ratio, camera-box match rate under ``cam_proj``."""
    cd = camera_detections(cam_true, vis, CAM_SEED_BASE + 100 * seed + k)
    _, st = fuse(cam_proj, r["detections"], cd)
    return {"frame": k, "n_points": int(len(xyz)), "ground_inlier_ratio": g["inliers"] / max(1, g["candidates"]),
            "fusion_match_rate": st["cam_match_rate"]}


def _pct(v, q):
    return r6(np.percentile(v, q)) if len(v) else None


def _fov_counts(e, dets, vis, cam):
    """TP/FP/FN restricted to the camera field of view (a TP counts by its label, an FP by its detection)."""
    vfov = [box_2d(cam, b) is not None for b in vis]
    dfov = [box_2d(cam, d) is not None for d in dets]
    tp = sum(vfov[m["gt"]] for m in e["tp"])
    fp = sum(dfov[i] for i in e["fp"])
    fn = sum(vfov[j] for j in e["fn"])
    return tp, fp, fn


def _prf(tp, fp, fn):
    return (tp / (tp + fp) if tp + fp else 0.0), (tp / (tp + fn) if tp + fn else 0.0)


def run_extrinsic(cache, verbose=True, *, write_results=True):
    """LiDAR-to-camera calibration error: pixel error of projected GT boxes, 2D IoU, and what it does to fusion."""
    cam_true = default_camera()
    rows = []
    for setting in SETTINGS:
        for dt, yaw in EXTRINSIC_GRID:
            cam_bad = default_camera(extrinsic_delta=extrinsic_delta(dt, yaw))
            px, depth, ious = [], [], []
            fus = {"tp": 0, "fp": 0, "fn": 0}
            matched = total = 0
            for seed in SEEDS:
                c = cache[(setting, seed)]
                for k, (f, r, vis) in enumerate(zip(c["F"], c["R"], c["V"])):
                    for b in vis:
                        K = box_corners(b)
                        uv0, z0, ok0 = project_points(cam_true, K, clip=False)
                        uv1, _, ok1 = project_points(cam_bad, K, clip=False)
                        ok = ok0 & ok1
                        if ok.any():
                            px.extend(np.hypot(*(uv1[ok] - uv0[ok]).T).tolist())
                            depth.extend([float(np.hypot(b["x"], b["y"]))] * int(ok.sum()))
                        t, m = box_2d(cam_true, b), box_2d(cam_bad, b)
                        if t is not None:
                            ious.append(iou_2d(t, m) if m is not None else 0.0)
                    cd = camera_detections(cam_true, vis, CAM_SEED_BASE + 100 * seed + k)
                    kept, st = fuse(cam_bad, r["detections"], cd)
                    e = evaluate_detections(kept, vis, max_range=EVAL_RANGE)
                    for key, v in zip(("tp", "fp", "fn"), _fov_counts(e, kept, vis, cam_true)):
                        fus[key] += v
                    matched += st["n_matched"]
                    total += len(cd)
            px, depth = np.array(px), np.array(depth)
            near, far = px[depth < 20], px[depth >= 20]
            fp_, fr_ = _prf(fus["tp"], fus["fp"], fus["fn"])
            rows.append({"setting": setting, "dt_m": dt, "yaw_deg": yaw, "n_boxes": len(ious),
                         "px_median": r6(np.median(px)), "px_p90": r6(np.percentile(px, 90)),
                         "px_median_lt20m": r6(np.median(near)) if len(near) else None,
                         "px_median_ge20m": r6(np.median(far)) if len(far) else None,
                         "mean_iou_2d": r6(np.mean(ious)), "fusion_recall_fov": r6(fr_), "fusion_precision_fov": r6(fp_),
                         "cam_match_rate": r6(matched / total if total else 0.0)})
            if verbose and (dt, yaw) in ((0.0, 0.0), (0.1, 2.0), (0.2, 5.0)):
                r_ = rows[-1]
                print(f"[extrinsic] {setting} dt={dt:g} m yaw={yaw:g} deg: median {r_['px_median']:.1f} px, "
                      f"2D IoU {r_['mean_iou_2d']:.3f}, fusion R {r_['fusion_recall_fov']:.3f} P {r_['fusion_precision_fov']:.3f}")
    if write_results:
        write_csv(EXTRINSIC_CSV, EXTRINSIC_FIELDS, rows)
    return {"csv": "results/extrinsic.csv", "camera": "cam01", "dt_m": [0.0, 0.1, 0.2], "yaw_deg": [0.0, 2.0, 5.0],
            "rows": rows, "yaw_px_rule": "shift at the optical axis ~ fx * tan(yaw), fx = 1000: 35 px at 2 deg, 87 px at 5 deg",
            "note": "calibration error only; LiDAR points and detections are unchanged, camera boxes come from the true camera"}


def run_fusion(cache, verbose=True, iou_thr=DEFAULT_IOU_THR, *, write_results=True):
    """Precision/recall before vs after late fusion with the true calibration (all labels, and camera field of view)."""
    cam = default_camera()
    rows, ms = [], []
    summary = {}
    for setting in SETTINGS:
        acc = {"all": [[0, 0, 0], [0, 0, 0]], "fov": [[0, 0, 0], [0, 0, 0]]}
        matched = total = 0
        for seed in SEEDS:
            c = cache[(setting, seed)]
            for k, (r, vis) in enumerate(zip(c["R"], c["V"])):
                t0 = time.perf_counter()
                cd = camera_detections(cam, vis, CAM_SEED_BASE + 100 * seed + k)
                kept, st = fuse(cam, r["detections"], cd, iou_thr)
                ms.append((time.perf_counter() - t0) * 1000)
                matched += st["n_matched"]
                total += len(cd)
                for i, dets in enumerate((r["detections"], kept)):
                    e = evaluate_detections(dets, vis, max_range=EVAL_RANGE)
                    for j, v in enumerate((len(e["tp"]), len(e["fp"]), len(e["fn"]))):
                        acc["all"][i][j] += v
                    for j, v in enumerate(_fov_counts(e, dets, vis, cam)):
                        acc["fov"][i][j] += v
        for scope in ("all", "fov"):
            (b, a) = acc[scope]
            pb, rb = _prf(*b)
            pa, ra = _prf(*a)
            rows.append({"setting": setting, "scope": scope, "before_precision": r6(pb), "before_recall": r6(rb),
                         "after_precision": r6(pa), "after_recall": r6(ra), "tp_before": b[0], "fp_before": b[1],
                         "fn_before": b[2], "tp_after": a[0], "fp_after": a[1], "fn_after": a[2]})
            if verbose:
                print(f"[fusion] {setting} {scope:3s}: P {pb:.3f} -> {pa:.3f}, R {rb:.3f} -> {ra:.3f}")
        summary[setting] = {"cam_match_rate": r6(matched / total if total else 0.0)}
    if write_results:
        write_csv(FUSION_CSV, FUSION_FIELDS, rows)
    return {"csv": "results/fusion.csv", "iou_thr": iou_thr, "pixel_sigma": PIXEL_SIGMA, "miss_rate": MISS_RATE,
            "camera": "cam01", "rows": rows, "by_setting": summary,
            "fusion_ms_mean": round(float(np.mean(ms)), 3), "fusion_ms_p95": round(float(np.percentile(ms, 95)), 3),
            "note": "synthetic camera boxes (projected GT + noise + misses, no false positives): precision gain is optimistic, "
                    "recall cost comes from camera misses; LiDAR detections outside the camera field of view are kept"}


def run_latency(cache, verbose=True):
    """Per-frame latency of the whole pipeline (ground + clustering + boxes), mean / p50 / p95, pooled over seeds 0-4."""
    rows = []
    for setting in SETTINGS:
        for method in ("grid", "dbscan"):
            if method == "grid":
                times = [r["total_ms"] for seed in SEEDS for r in cache[(setting, seed)]["R"]]
            else:
                times = [run_pipeline(f["xyz"], **pipeline_opts("dbscan"))["total_ms"]
                         for seed in SEEDS for f in cache[(setting, seed)]["F"]]
            row = {"method": method, "setting": setting, "frames": len(times), "ms_mean": round(float(np.mean(times)), 2),
                   "ms_p50": round(float(np.percentile(times, 50)), 2), "ms_p95": round(float(np.percentile(times, 95)), 2)}
            rows.append(row)
            if verbose:
                print(f"[latency] {setting} {method}: mean {row['ms_mean']:.1f} p50 {row['ms_p50']:.1f} p95 {row['ms_p95']:.1f} ms")
    return {"rows": rows, "note": "wall-clock on this machine, single thread, not compared by verify.py (only presence and p50 <= p95)"}


def _flag_rate(frames, th, which=("DEGRADED", "UNRELIABLE")):
    from lidarlab.reliability import reliability_flag  # noqa: PLC0415
    if not frames:
        return None
    return float(np.mean([reliability_flag(f, th) in which for f in frames]))


def tune_reliability(frames_by_cond):
    """Thresholds from the dev-seed frames only: degraded = 0.9 x 2nd percentile of clean values, unreliable = k * median(clean)."""
    from lidarlab.reliability import SIGNALS  # noqa: PLC0415
    clean = frames_by_cond[("none", 0.0)]
    med = {n: float(np.median([f[n] for f in clean if f.get(n) is not None])) for n in SIGNALS}
    deg = {n: DEGRADED_MARGIN * float(np.percentile([f[n] for f in clean if f.get(n) is not None], 2)) for n in SIGNALS}
    severe = [("noise", 0.2), ("dropout", 0.75), ("sector", 90.0), ("extrinsic", 0.2)]
    mild = [("none", 0.0), ("noise", 0.05), ("dropout", 0.25)]
    best = None
    for k in RELIABILITY_K_GRID:
        th = {n: {"degraded": r6(deg[n]), "unreliable": r6(min(k * med[n], deg[n]))} for n in SIGNALS}
        hit = np.mean([_flag_rate(frames_by_cond[c], th, ("UNRELIABLE",)) for c in severe])
        false = np.mean([_flag_rate(frames_by_cond[c], th, ("UNRELIABLE",)) for c in mild])
        sc = float(hit - 2 * false)
        if best is None or sc > best[0] + 1e-12:
            best = (sc, k, th)
    return best[2], {"k": best[1], "score": r6(best[0]), "severe": [f"{a} {b:g}" for a, b in severe],
                     "mild": [f"{a} {b:g}" for a, b in mild]}


def run_reliability(cache, verbose=True, *, write_results=True):
    """Bonus C: tune the flag on seeds 0-2, report per-fault detection recall on seeds 3-4."""
    from lidarlab.reliability import reliability_flag  # noqa: PLC0415
    try:
        reliability_flag({"point_retention": 1.0, "ground_inlier_ratio": 1.0, "fusion_match_rate": 1.0})
    except NotImplementedError:
        if write_results:
            Path(RELIABILITY_CSV).unlink(missing_ok=True)
        if verbose:
            print("[reliability] bonus C not implemented -> section marked not_implemented")
        return {"status": "not_implemented"}
    raw = []
    run_faults(verbose=False, collect=raw)
    cam = default_camera()
    for dt, yaw in EXTRINSIC_LEVELS:  # calibration faults reuse the clean runs (only the projection changes)
        bad = default_camera(extrinsic_delta=extrinsic_delta(dt, yaw))
        for seed in SEEDS:
            c = cache[("easy", seed)]
            for k, (f, r, g, vis) in enumerate(zip(c["F"], c["R"], c["G"], c["V"])):
                raw.append(dict(reliability_signals(f["xyz"], r, g, vis, cam, bad, seed, k), condition="extrinsic",
                                level=dt, seed=seed, yaw_deg=yaw))
    for r_ in raw:
        r_.setdefault("yaw_deg", 0.0)
    clean_dev = [r_ for r_ in raw if r_["condition"] == "none" and r_["seed"] in DEV_SEEDS]
    nominal = float(np.median([r_["n_points"] for r_ in clean_dev]))
    for r_ in raw:
        r_["point_retention"] = r_["n_points"] / nominal
    by_dev = {}
    for r_ in raw:
        if r_["seed"] in DEV_SEEDS:
            by_dev.setdefault((r_["condition"], r_["level"]), []).append(r_)
    # the two extrinsic levels share condition "extrinsic": key them by level for reporting, pool dt=0.2 for tuning
    th, tuning = tune_reliability(by_dev)
    conds = []
    for r_ in raw:
        key = (r_["condition"], r_["level"], r_["yaw_deg"])
        if key not in conds:
            conds.append(key)
    rows = []
    for cond, level, yaw in conds:
        sel = [r_ for r_ in raw if (r_["condition"], r_["level"], r_["yaw_deg"]) == (cond, level, yaw)]
        dev = [r_ for r_ in sel if r_["seed"] in DEV_SEEDS]
        held = [r_ for r_ in sel if r_["seed"] in HELD_SEEDS]
        name = cond if cond != "extrinsic" else f"extrinsic {level:g} m / {yaw:g} deg"
        rows.append({"condition": name if cond == "extrinsic" else cond, "level": level,
                     "dev_flagged": r6(_flag_rate(dev, th)), "held_flagged": r6(_flag_rate(held, th)),
                     "held_unreliable": r6(_flag_rate(held, th, ("UNRELIABLE",))), "held_frames": len(held)})
        if verbose:
            print(f"[reliability] {rows[-1]['condition']:>26s} {rows[-1]['level']:>6g}: flagged dev {rows[-1]['dev_flagged']:.2f}, "
                  f"held-out {rows[-1]['held_flagged']:.2f} (UNRELIABLE {rows[-1]['held_unreliable']:.2f})")
    # clean hard setting: false-alarm check on a different scene density, no fault applied
    hard = []
    for seed in HELD_SEEDS:
        c = cache[("hard", seed)]
        for k, (f, r, g, vis) in enumerate(zip(c["F"], c["R"], c["G"], c["V"])):
            sg = reliability_signals(f["xyz"], r, g, vis, cam, cam, seed, k)
            sg["point_retention"] = sg["n_points"] / nominal
            hard.append(sg)
    clean_held = [r_ for r_ in raw if r_["condition"] == "none" and r_["seed"] in HELD_SEEDS]
    if write_results:
        write_csv(RELIABILITY_CSV, RELIABILITY_FIELDS, rows)
    return {"status": "ok", "csv": "results/reliability.csv", "signals": ["point_retention", "ground_inlier_ratio", "fusion_match_rate"],
            "nominal_points": r6(nominal), "thresholds": th, "tuning": tuning, "tuned_on_seeds": list(DEV_SEEDS),
            "reported_on_seeds": list(HELD_SEEDS), "rows": rows,
            "false_alarm_clean_easy_held": r6(_flag_rate(clean_held, th)),
            "false_alarm_clean_hard_held": r6(_flag_rate(hard, th)),
            "note": "recall of the flag = share of faulted frames flagged DEGRADED or UNRELIABLE; extrinsic rows reuse clean LiDAR "
                    "signals so only the fusion match rate can react"}


def run_failures_all(verbose=True):
    """FN-by-stage and FP-by-kind summed over seeds 0-4 for both settings (default pipeline)."""
    out = {}
    for setting in SETTINGS:
        fn_st, fp_k = {k: 0 for k in FN_STAGES}, {k: 0 for k in FP_KINDS}
        for seed in SEEDS:
            r = run_pipeline_cmd(seed=seed, setting=setting, verbose=False)
            for k, v in r["failures"]["fn_by_stage"].items():
                fn_st[k] += v
            for k, v in r["failures"]["fp_by_kind"].items():
                fp_k[k] += v
        out[setting] = {"fn_by_stage": fn_st, "fp_by_kind": fp_k}
        if verbose:
            print(f"[failures] {setting}: FN {fn_st}; FP {fp_k}")
    return out


def run_viewer(seed=0, setting="easy"):
    out = os.path.join(ROOT, "runs", f"viewer-{setting}-s{seed}")
    path = D.write_synthetic(out, seed, setting, frames=12)
    page = os.path.join(ROOT, "viewer", "realdata.html")
    print(f"[viewer] wrote {path}")
    print(f"  1. open {page} in Chrome/Edge/Firefox (double-click, no server needed)")
    print(f"  2. click the folder button and pick: {path}")
    print("  3. the page reads the files locally; nothing is uploaded.")
    print("  Own ONCE-style data (e.g. VinFast under NDA) works the same way; never commit it or screenshots of it.")
    return path


# ----------------------------------------------------------------------------- CLI

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pipeline", help="one pipeline run -> results.json['pipeline'] (synthetic) or runs/ (real data)")
    p.add_argument("--seq", default="synthetic", help="'synthetic' or a ONCE-style sequence folder")
    p.add_argument("--labels", default=None, help="label folder when labels live outside --seq (real data)")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--setting", choices=SETTINGS, default="easy")
    p.add_argument("--cluster", choices=("grid", "dbscan"), default="grid")
    p.add_argument("--cluster-dist", type=float, default=None, help="grid cell size or DBSCAN eps (m)")
    p.add_argument("--ground", choices=("ransac", "patchwork"), default="ransac")
    p.add_argument("--ground-dist", type=float, default=0.15, help="RANSAC inlier distance (m)")
    p.add_argument("--ground-iters", type=int, default=None,
                   help="RANSAC iterations (default %d)" % PIPELINE_DEFAULTS["ground"]["iters"])
    p.add_argument("--h-min", type=float, default=0.25, help="minimum height above ground for object points (m)")
    p.add_argument("--box", choices=("lshape", "aabb"), default="lshape")
    p.add_argument("--frames", type=int, default=FRAMES)
    p.add_argument("--key", default="pipeline", help="results.json key (e.g. pipeline_patchwork); must start with 'pipeline'")
    sub.add_parser("sweep", help="ground x cluster sweep -> results/sweep.csv")
    sub.add_parser("select", help="re-read results/sweep.csv: best F1 on seeds 0-2, reported on seeds 3-4")
    sub.add_parser("faults", help="noise / dropout robustness")
    for name, hlp in (("extrinsic", "calibration error -> results/extrinsic.csv"), ("fusion", "late fusion before/after -> results/fusion.csv"),
                      ("latency", "mean/p50/p95 ms per frame"), ("reliability", "bonus C reliability flag")):
        sub.add_parser(name, help=hlp)
    v = sub.add_parser("viewer", help="write a synthetic sequence for viewer/realdata.html")
    v.add_argument("--seed", type=int, default=0)
    v.add_argument("--setting", choices=SETTINGS, default="easy")
    sub.add_parser("all", help="run the required experiments and save results")
    a = ap.parse_args(argv)

    t0 = time.perf_counter()
    if a.cmd == "pipeline":
        if not a.key.startswith("pipeline"):
            ap.error("--key must start with 'pipeline'")
        if a.ground == "patchwork":
            try:
                import pypatchworkpp  # noqa: F401, PLC0415
            except ImportError:
                print("[skip] Patchwork++ is optional and not installed: pip install pypatchworkpp")
                return 2
        out = run_pipeline_cmd(a.seq, a.seed, a.setting, a.cluster, a.cluster_dist, a.ground_dist, a.h_min, a.box, a.ground,
                               a.frames, a.labels, ground_iters=a.ground_iters)
        if a.seq == "synthetic":
            res = load_results()
            res[a.key] = out
            save_results(res)
            print(f"wrote results.json['{a.key}']")
        else:
            os.makedirs(os.path.join(ROOT, "runs"), exist_ok=True)
            path = os.path.join(ROOT, "runs", "real_summary.json")
            out.pop("per_frame")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(out, f, indent=1)
            print(f"wrote {path} (aggregate numbers only; runs/ is git-ignored)")
    elif a.cmd == "sweep":
        rows, summ = run_sweep()
        res = load_results()
        res["sweep"] = summ
        save_results(res)
    elif a.cmd == "select":
        with open(SWEEP_CSV, newline="", encoding="utf-8") as f:
            rows = [{k: (v if k in ("setting", "cluster") else float(v)) for k, v in r.items()} for r in csv.DictReader(f)]
        print_selection(dev_select(rows))
    elif a.cmd == "faults":
        res = load_results()
        res["faults"] = run_faults()
        save_results(res)
    elif a.cmd in ("extrinsic", "fusion", "latency", "reliability"):
        cache = build_cache()
        res = load_results()
        res[a.cmd] = {"extrinsic": run_extrinsic, "fusion": run_fusion, "latency": run_latency, "reliability": run_reliability}[a.cmd](cache)
        save_results(res)
    elif a.cmd == "viewer":
        run_viewer(a.seed, a.setting)
    elif a.cmd == "all":
        res = load_results()
        # Preserve previously generated optional results. Bonus C runs via its own command.
        res = {k: v for k, v in res.items() if k.startswith("pipeline_") or k == "reliability"}
        res["pipeline"] = run_pipeline_cmd()
        res["boxes"] = run_box_compare()
        res["failures"] = run_failures_all()
        res["faults"] = run_faults()
        _, res["sweep"] = run_sweep()
        cache = build_cache()
        res["extrinsic"] = run_extrinsic(cache)
        res["fusion"] = run_fusion(cache)
        res["latency"] = run_latency(cache)
        save_results(res)
        print_selection(res["sweep"]["dev_select"])
        print(f"wrote results.json and {os.path.relpath(SWEEP_CSV, ROOT)}")
    print(f"done in {time.perf_counter() - t0:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
