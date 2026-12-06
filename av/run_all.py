"""Day 22 · LiDAR perception lab: run the pipeline, the sweep, the fault test and the viewer helper.

    python run_all.py all                       # defaults, < 2 minutes, writes results.json + results/sweep.csv
    python run_all.py pipeline --seed 0 --setting hard --cluster dbscan
    python run_all.py sweep
    python run_all.py select                    # best F1 on seeds 0-2 from results/sweep.csv, reported on seeds 3-4
    python run_all.py faults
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
import platform
import sys
import time

import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from lidarlab import data as D  # noqa: E402
from lidarlab.diagnose import FN_STAGES, FP_KINDS, diagnose_frame  # noqa: E402
from lidarlab.faults import apply_fault  # noqa: E402
from lidarlab.ground import ransac_ground  # noqa: E402
from lidarlab.perception import PIPELINE_DEFAULTS, evaluate_detections, run_pipeline, visible_labels  # noqa: E402

RESULTS = os.path.join(ROOT, "results.json")
SWEEP_CSV = os.path.join(ROOT, "results", "sweep.csv")
FRAMES = 6                       # frames per synthetic sequence (keeps `all` well under 2 minutes)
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
                "recall_0.5", "recall_1", "recall_2", "recall_4", "ms_per_frame"]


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
    for f, r in zip(F, R):
        vis, _ = visible_labels(f["xyz"], f["labels"], MIN_POINTS)
        e = evaluate_detections(r["detections"], vis, max_range=EVAL_RANGE)
        dg = diagnose_frame(f["xyz"], r, e, vis, all_labels=f["labels"])
        for k, v in dg["fn"].items():
            fn_st[k] += v
        for k, v in dg["fp"].items():
            fp_k[k] += v
        per_frame.append({"index": f["index"], "n_gt": len(vis), "tp": len(e["tp"]), "fp": len(e["fp"]), "fn": len(e["fn"]),
                          "stages": [{"name": s["name"], "count": s["count"], "ms": round(s["ms"], 3)} for s in r["stages"]]})
    summ = score(F, R)
    by_dist = {f"recall_{d:g}": r6(score(F, R, d)["recall"]) for d in MAX_DISTS}
    stage_ms = {}
    for pf in per_frame:
        for s in pf["stages"]:
            stage_ms[s["name"]] = stage_ms.get(s["name"], 0.0) + s["ms"] / len(per_frame)
    out = {"config": {"seq": "synthetic" if seq == "synthetic" else "real", "seed": seed, "setting": setting, "cluster": cluster,
                      "cluster_dist": cluster_dist, "ground_dist": ground_dist, "h_min": h_min, "box": box, "ground": ground,
                      "ground_iters": opts["ground"]["iters"],
                      "frames": len(F)},
           "summary": {k: (r6(v) if isinstance(v, float) else v) for k, v in summ.items()} | by_dist,
           "failures": {"fn_by_stage": fn_st, "fp_by_kind": fp_k},
           "stage_ms_mean": {k: round(v, 3) for k, v in stage_ms.items()},
           "per_frame": per_frame}
    if verbose:
        s = out["summary"]
        print(f"[pipeline] {out['config']['seq']} seed={seed} {setting} {cluster} box={box} ground={ground}: "
              f"P={s['precision']:.3f} R={s['recall']:.3f} mIoU={s['mean_iou']:.3f} (TP {s['tp']}, FP {s['fp']}, FN {s['fn']})")
        print(f"           FN by stage {fn_st}; FP by kind {fp_k}")
        print("           mean ms/stage " + ", ".join(f"{k} {v:.1f}" for k, v in out["stage_ms_mean"].items()))
    return out


def run_sweep(verbose=True):
    """Ground threshold x cluster distance x {grid, dbscan} on seeds 0-4, easy and hard."""
    rows = []
    for setting in SETTINGS:
        for seed in SEEDS:
            F = D.synthetic_frames(seed, setting, FRAMES)
            for gd in GROUND_DISTS:
                grounds = [ransac_ground(f["xyz"], **dict(PIPELINE_DEFAULTS["ground"], dist=gd)) for f in F]
                for cluster, dists in CLUSTER_DISTS.items():
                    for cd in dists:
                        opts = pipeline_opts(cluster, cd, gd)
                        t0 = time.perf_counter()
                        R = [run_pipeline(f["xyz"], ground_result=g, **opts) for f, g in zip(F, grounds)]
                        ms = (time.perf_counter() - t0) * 1000 / len(F)
                        s = score(F, R)
                        n_gt = s["tp"] + s["fn"]
                        row = {"setting": setting, "seed": seed, "cluster": cluster, "cluster_dist": cd, "ground_dist": gd,
                               "frames": len(F), "n_gt": n_gt, "n_det": s["tp"] + s["fp"], "tp": s["tp"], "fp": s["fp"], "fn": s["fn"],
                               "precision": r6(s["precision"]), "recall": r6(s["recall"]), "mean_iou": r6(s["mean_iou"])}
                        for d in MAX_DISTS:
                            row[f"recall_{d:g}"] = r6(score(F, R, d)["recall"]) if d != 2.0 else row["recall"]
                        row["ms_per_frame"] = round(ms, 2)
                        rows.append(row)
        if verbose:
            print(f"[sweep] {setting}: {sum(r['setting'] == setting for r in rows)} rows")
    os.makedirs(os.path.dirname(SWEEP_CSV), exist_ok=True)
    with open(SWEEP_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=SWEEP_FIELDS)
        w.writeheader()
        w.writerows(rows)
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
                      "ms_per_frame": round(float(np.mean([r["ms_per_frame"] for r in rs])), 2)})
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


def run_faults(verbose=True):
    """Recall/precision under LiDAR noise, random dropout and a blocked 90-degree sector (easy, seeds 0-4)."""
    rows = []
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
            for f, r in zip(F, R):
                vis, _ = visible_labels(f["xyz"], f["labels"], MIN_POINTS)
                e = evaluate_detections(r["detections"], vis, max_range=EVAL_RANGE)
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
    v = sub.add_parser("viewer", help="write a synthetic sequence for viewer/realdata.html")
    v.add_argument("--seed", type=int, default=0)
    v.add_argument("--setting", choices=SETTINGS, default="easy")
    sub.add_parser("all", help="pipeline + boxes + failures + faults + sweep (defaults)")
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
    elif a.cmd == "viewer":
        run_viewer(a.seed, a.setting)
    elif a.cmd == "all":
        res = load_results()
        res = {k: v for k, v in res.items() if k.startswith("pipeline_")}  # keep optional extra runs
        res["pipeline"] = run_pipeline_cmd()
        res["boxes"] = run_box_compare()
        res["failures"] = run_failures_all()
        res["faults"] = run_faults()
        _, res["sweep"] = run_sweep()
        save_results(res)
        print_selection(res["sweep"]["dev_select"])
        print(f"wrote results.json and {os.path.relpath(SWEEP_CSV, ROOT)}")
    print(f"done in {time.perf_counter() - t0:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
