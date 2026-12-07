"""Self-check for the Day 22 AV track. Run from inside this folder:

    python verify.py            # tests + results.json / results/sweep.csv schema (+ report.md if present)
    python verify.py --rerun    # also re-runs the deterministic pipeline and box-fit steps and compares

Prints one [PASS]/[FAIL] line per item, then "N/M mục PASS". Exit code 0 only if everything passes.
"""
import argparse
import csv
import json
import math
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
RESULTS = os.path.join(ROOT, "results.json")
SWEEP_CSV = os.path.join(ROOT, "results", "sweep.csv")
REPORT = os.path.join(ROOT, "report.md")
TOP_KEYS = ("pipeline", "boxes", "failures", "faults", "sweep", "meta")
TOL = 1e-6

checks = []


def check(name, ok, detail=""):
    checks.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
    return ok


def all_finite(x):
    if isinstance(x, bool) or x is None or isinstance(x, str):
        return True
    if isinstance(x, (int, float)):
        return math.isfinite(x)
    if isinstance(x, dict):
        return all(all_finite(v) for v in x.values())
    if isinstance(x, (list, tuple)):
        return all(all_finite(v) for v in x)
    return True


def close(a, b, path=""):
    """First mismatch between two JSON-like values, or None."""
    if isinstance(a, dict) and isinstance(b, dict):
        for k in a:
            if k not in b:
                return f"{path}.{k} missing"
            m = close(a[k], b[k], f"{path}.{k}")
            if m:
                return m
        return None
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return None if abs(a - b) <= TOL * max(1.0, abs(a)) else f"{path}: {a} vs {b}"
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return f"{path}: length {len(a)} vs {len(b)}"
        for i, (x, y) in enumerate(zip(a, b)):
            m = close(x, y, f"{path}[{i}]")
            if m:
                return m
        return None
    return None if a == b else f"{path}: {a!r} vs {b!r}"


def run_tests():
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], cwd=ROOT,
                       capture_output=True, text=True)
    tail = (r.stdout.strip().splitlines() or ["(no output)"])[-1]
    check("pytest: tất cả test đều pass", r.returncode == 0, tail)


def check_results():
    if not check("results.json tồn tại", os.path.exists(RESULTS), "" if os.path.exists(RESULTS) else "chạy: python run_all.py all"):
        return None
    try:
        with open(RESULTS, encoding="utf-8") as f:
            res = json.load(f)
    except ValueError as exc:
        check("results.json đọc được", False, str(exc))
        return None
    missing = [k for k in TOP_KEYS if k not in res]
    check("results.json có đủ khoá " + ", ".join(TOP_KEYS), not missing, f"thiếu {missing}" if missing else "")
    check("results.json: mọi số đều hữu hạn (không NaN/inf)", all_finite(res))
    p = res.get("pipeline", {})
    s = p.get("summary", {})
    need = ("tp", "fp", "fn", "precision", "recall", "mean_iou", "recall_0.5", "recall_1", "recall_2", "recall_4")
    check("pipeline.summary có P/R/mIoU và recall theo 0.5/1/2/4 m", all(k in s for k in need))
    ok = all(0 <= s.get(k, -1) <= 1 for k in ("precision", "recall", "mean_iou"))
    check("pipeline: precision, recall, mean_iou nằm trong [0, 1]", ok)
    fails = p.get("failures", {})
    check("pipeline.failures có fn_by_stage và fp_by_kind",
          isinstance(fails.get("fn_by_stage"), dict) and isinstance(fails.get("fp_by_kind"), dict))
    if "fn_by_stage" in fails:
        check("tổng FN theo giai đoạn = FN của pipeline", sum(fails["fn_by_stage"].values()) == s.get("fn"))
    boxes = res.get("boxes", {})
    check("boxes: có lshape và aabb cho easy và hard",
          all(st in boxes and {"lshape", "aabb"} <= set(boxes[st]) for st in ("easy", "hard")))
    faults = res.get("faults", [])
    check("faults: có dòng 'none' và ít nhất 3 loại lỗi cảm biến",
          any(f.get("fault") == "none" for f in faults) and len({f.get("fault") for f in faults}) >= 4)
    return res


def check_csv(res):
    if not check("results/sweep.csv tồn tại", os.path.exists(SWEEP_CSV)):
        return
    from run_all import SWEEP_FIELDS  # noqa: PLC0415
    with open(SWEEP_CSV, newline="", encoding="utf-8") as f:
        rd = csv.DictReader(f)
        rows = list(rd)
        fields = rd.fieldnames or []
    check("sweep.csv có đúng các cột", fields == SWEEP_FIELDS, "" if fields == SWEEP_FIELDS else f"cột: {fields}")
    check("sweep.csv có dữ liệu", len(rows) > 0, f"{len(rows)} dòng")
    if res and isinstance(res.get("sweep"), dict) and "rows" in res["sweep"]:
        check("số dòng sweep.csv khớp results.json", len(rows) == res["sweep"]["rows"])


def check_extensions(res):
    """Extrinsic / fusion / latency / reliability sections (added after the first release; schema and sanity only)."""
    if not res:
        return
    from run_all import EXTRINSIC_FIELDS, FUSION_FIELDS, RELIABILITY_FIELDS  # noqa: PLC0415
    have = [k for k in ("extrinsic", "fusion", "latency", "reliability") if k in res]
    check("results.json có extrinsic, fusion, latency, reliability", len(have) == 4,
          "" if len(have) == 4 else f"thiếu {[k for k in ('extrinsic', 'fusion', 'latency', 'reliability') if k not in have]}; chạy: python run_all.py all")
    ex = res.get("extrinsic", {}).get("rows", [])
    zero = [r for r in ex if r["dt_m"] == 0 and r["yaw_deg"] == 0]
    check("extrinsic: dt=0, yaw=0 cho sai số 0 px và IoU 2D = 1", bool(zero) and all(r["px_median"] == 0 and r["mean_iou_2d"] == 1 for r in zero))
    for st in ("easy", "hard"):
        e = {(r["dt_m"], r["yaw_deg"]): r for r in ex if r["setting"] == st}
        ok = (0.1, 2.0) in e and (0.2, 5.0) in e and 0 < e[(0.1, 2.0)]["px_median"] < e[(0.2, 5.0)]["px_median"] \
            and e[(0.2, 5.0)]["mean_iou_2d"] < e[(0.1, 2.0)]["mean_iou_2d"] < 1
        check(f"extrinsic ({st}): lỗi càng lớn thì px tăng và IoU 2D giảm", ok)
    fu = res.get("fusion", {}).get("rows", [])
    check("fusion: có dòng all và fov cho easy và hard, precision/recall trước và sau trong [0, 1]",
          len(fu) == 4 and all(0 <= r[k] <= 1 for r in fu for k in ("before_precision", "before_recall", "after_precision", "after_recall")))
    check("fusion: lọc bằng camera không làm precision (fov) giảm", all(r["after_precision"] >= r["before_precision"] for r in fu if r["scope"] == "fov"))
    lat = res.get("latency", {}).get("rows", [])
    check("latency: mean/p50/p95 dương và p50 <= p95 cho grid và dbscan",
          len(lat) == 4 and all(0 < r["ms_p50"] <= r["ms_p95"] and r["ms_mean"] > 0 for r in lat))
    rel = res.get("reliability", {})
    if rel.get("status") == "not_implemented":
        print("[INFO] reliability: Bonus C chưa làm — bỏ qua kiểm tra chi tiết")
    else:
        rr = rel.get("rows", [])
        check("reliability: có ngưỡng, độ nhạy theo từng lỗi trên seed 3-4, và tỉ lệ báo động giả trên dữ liệu sạch",
              rel.get("status") == "ok" and len(rr) >= 8 and "false_alarm_clean_easy_held" in rel
              and rel.get("tuned_on_seeds") == [0, 1, 2] and rel.get("reported_on_seeds") == [3, 4]
              and all(0 <= r["held_flagged"] <= 1 for r in rr))
    for key, name, fields in (("extrinsic", "extrinsic.csv", EXTRINSIC_FIELDS), ("fusion", "fusion.csv", FUSION_FIELDS),
                              ("reliability", "reliability.csv", RELIABILITY_FIELDS)):
        if key == "reliability" and rel.get("status") == "not_implemented":
            continue
        path = os.path.join(ROOT, "results", name)
        if not os.path.exists(path):
            check(f"results/{name} tồn tại", False)
            continue
        with open(path, newline="", encoding="utf-8") as f:
            rd = csv.DictReader(f)
            n = len(list(rd))
            check(f"results/{name}: đúng cột, khớp số dòng của results.json", (rd.fieldnames or []) == fields and n == len(res[key]["rows"]))


def check_report(res):
    if not os.path.exists(REPORT):
        print("[INFO] chưa có report.md — bỏ qua phần kiểm tra báo cáo")
        return
    text = open(REPORT, encoding="utf-8").read()
    nums = re.findall(r"(?<![\w.])\d+(?:[.,]\d+)?", text)
    check("report.md có số đo (>= 8 con số)", len(nums) >= 8, f"{len(nums)} con số")
    left = [m for m in ("<điền", "TODO", "...") if m in text]
    check("report.md không còn chỗ trống của template", not left, f"còn: {left}" if left else "")
    if res and "pipeline" in res:
        s = res["pipeline"]["summary"]
        cands = {f"{s[k]:.2f}" for k in ("precision", "recall", "mean_iou")} | \
                {f"{s[k]:.3f}" for k in ("precision", "recall", "mean_iou")}
        hit = any(c in text or c.replace(".", ",") in text for c in cands)
        check("report.md trích ít nhất một số P/R/mIoU của pipeline trong results.json", hit)


def rerun(res):
    import run_all as R  # noqa: PLC0415
    cfg = res["pipeline"]["config"]
    if cfg.get("seq") != "synthetic":
        check("rerun: pipeline trong results.json là dữ liệu tổng hợp", False, "chạy lại: python run_all.py all")
        return
    out = R.run_pipeline_cmd("synthetic", cfg["seed"], cfg["setting"], cfg["cluster"], cfg["cluster_dist"],
                             cfg["ground_dist"], cfg["h_min"], cfg["box"], cfg["ground"], cfg["frames"],
                             verbose=False, ground_iters=cfg.get("ground_iters"))
    m = close(out["summary"], res["pipeline"]["summary"], "summary") or \
        close(out["failures"], res["pipeline"]["failures"], "failures")
    check("rerun: pipeline cho cùng kết quả (tất định)", m is None, m or "")
    boxes = R.run_box_compare(verbose=False)
    m = close(boxes, res["boxes"], "boxes")
    check("rerun: so sánh L-shape / AABB cho cùng kết quả", m is None, m or "")
    if all(k in res for k in ("extrinsic", "fusion")):  # deterministic parts only; latency is wall-clock and is not compared
        cache = R.build_cache(verbose=False)
        m = close(R.run_extrinsic(cache, verbose=False)["rows"], res["extrinsic"]["rows"], "extrinsic")
        check("rerun: extrinsic cho cùng kết quả (tất định)", m is None, m or "")
        m = close(R.run_fusion(cache, verbose=False)["rows"], res["fusion"]["rows"], "fusion")
        check("rerun: fusion cho cùng kết quả (tất định)", m is None, m or "")
        if res.get("reliability", {}).get("status") == "ok":
            m = close({k: v for k, v in R.run_reliability(cache, verbose=False).items()}, res["reliability"], "reliability")
            check("rerun: reliability (ngưỡng + độ nhạy) cho cùng kết quả", m is None, m or "")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rerun", action="store_true", help="re-run the deterministic steps and compare")
    ap.add_argument("--no-tests", action="store_true", help="skip pytest")
    a = ap.parse_args(argv)
    if not a.no_tests:
        run_tests()
    res = check_results()
    check_csv(res)
    check_extensions(res)
    check_report(res)
    if a.rerun and res and "pipeline" in res and "boxes" in res:
        try:
            rerun(res)
        except NotImplementedError as exc:
            check("rerun", False, f"chưa làm {exc}")
    n = sum(checks)
    print(f"{n}/{len(checks)} mục PASS")
    return 0 if n == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
