"""Self-check for the Day 22 AV track. Run from inside this folder:

    python verify.py            # tests, results.json, required CSVs and the individual report
    python verify.py --rerun    # also compares the deterministic outputs, including all 180 sweep rows

Prints one [PASS]/[FAIL] line per item, then "N/M mục PASS". Exit code 0 only if everything passes.
"""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
sys.path.insert(0, str(Path(ROOT).parent))
from day22_submission import find_report, numbered_report_sections  # noqa: E402

RESULTS = os.path.join(ROOT, "results.json")
SWEEP_CSV = os.path.join(ROOT, "results", "sweep.csv")
BONUS_C_TEST = "tests/test_extensions.py::test_reliability_flag_bonus_c"
TOP_KEYS = ("pipeline", "boxes", "failures", "faults", "sweep", "meta")
SWEEP_CONFIG = ("setting", "seed", "ground_dist", "cluster", "cluster_dist")
TOL = 1e-6
REPORT_NUMBER = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)?")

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
    if type(a) is bool or type(b) is bool:
        return None if type(a) is type(b) and a == b else f"{path}: {a!r} vs {b!r}"
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return None if math.isclose(a, b, abs_tol=TOL, rel_tol=0) else f"{path}: {a} vs {b}"
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return f"{path}: length {len(a)} vs {len(b)}"
        for i, (x, y) in enumerate(zip(a, b)):
            m = close(x, y, f"{path}[{i}]")
            if m:
                return m
        return None
    return None if a == b else f"{path}: {a!r} vs {b!r}"


def run_tests(*, bonus_c=False):
    selection = [BONUS_C_TEST] if bonus_c else ["tests", f"--deselect={BONUS_C_TEST}"]
    r = subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "-p", "no:cacheprovider", *selection],
                       cwd=ROOT, capture_output=True, encoding="utf-8", errors="replace")
    tail = (r.stdout.strip().splitlines() or ["(no output)"])[-1]
    label = "Bonus C: pytest" if bonus_c else "pytest: test bắt buộc"
    return check(label, r.returncode == 0, tail)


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
    core = {key: value for key, value in res.items() if key != "reliability"}
    check("results.json: số liệu bắt buộc hữu hạn (không NaN/inf)", all_finite(core))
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


def read_csv(path, fields, text_fields):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rd = csv.DictReader(f)
        if rd.fieldnames != fields:
            raise ValueError(f"cột không đúng: {rd.fieldnames}")
        rows = []
        for line, row in enumerate(rd, 2):
            if None in row or any(v is None or not v.strip() for v in row.values()):
                raise ValueError(f"dòng {line} sai số cột hoặc thiếu giá trị")
            try:
                parsed = {k: v if k in text_fields else float(v) for k, v in row.items()}
            except ValueError as exc:
                raise ValueError(f"dòng {line} có giá trị không phải số") from exc
            if not all_finite(parsed):
                raise ValueError(f"dòng {line} có NaN/inf")
            rows.append(parsed)
    return rows


def check_csv(res):
    from run_all import CLUSTER_DISTS, FRAMES, GROUND_DISTS, SEEDS, SETTINGS, SWEEP_FIELDS, sweep_summary

    try:
        rows = read_csv(SWEEP_CSV, SWEEP_FIELDS, {"setting", "cluster"})
    except (OSError, ValueError) as exc:
        check("results/sweep.csv đọc được và đúng cột", False, str(exc))
        return
    expected = [(st, seed, gd, cl, cd) for st in SETTINGS for seed in SEEDS for gd in GROUND_DISTS
                for cl, distances in CLUSTER_DISTS.items() for cd in distances]
    by_config = {tuple(row[k] for k in SWEEP_CONFIG): row for row in rows}
    if not check(f"sweep.csv đủ {len(expected)} cấu hình duy nhất",
                 len(rows) == len(expected) and by_config.keys() == set(expected), f"{len(rows)} dòng"):
        return
    for line, row in enumerate(rows, 2):
        tp, fp, fn = (row[k] for k in ("tp", "fp", "fn"))
        counts_ok = all(v >= 0 and v.is_integer() for v in (tp, fp, fn))
        metrics_ok = all(0 <= row[k] <= 1 for k in ("mean_iou", "recall_0.5", "recall_1", "recall_2", "recall_4"))
        if not (counts_ok and metrics_ok and row["frames"] == FRAMES
                and row["n_gt"] == tp + fn and row["n_det"] == tp + fp
                and abs(row["precision"] - (tp / (tp + fp) if tp + fp else 0)) <= TOL
                and abs(row["recall"] - (tp / (tp + fn) if tp + fn else 0)) <= TOL
                and row["recall_2"] == row["recall"]
                and row["ms_per_frame"] >= 0 and 0 <= row["ms_p50"] <= row["ms_p95"]):
            check("sweep.csv có số đo hợp lệ", False, f"dòng {line}")
            return
    check("sweep.csv có số đo hợp lệ", True)
    ordered_rows = [by_config[key] for key in expected]
    expected_summary = sweep_summary(ordered_rows)
    submitted_summary = res.get("sweep") if res else None
    mismatch = close(expected_summary, submitted_summary, "sweep")
    check("tóm tắt sweep trong results.json khớp sweep.csv", mismatch is None, mismatch or "")
    return ordered_rows


def check_extensions(res):
    """Check the required extrinsic, fusion and latency outputs."""
    if not res:
        return
    from run_all import EXTRINSIC_FIELDS, FUSION_FIELDS  # noqa: PLC0415

    missing = [key for key in ("extrinsic", "fusion", "latency") if key not in res]
    check("results.json có extrinsic, fusion, latency", not missing,
          f"thiếu {missing}, chạy python run_all.py all" if missing else "")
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
    check_output_csv("extrinsic.csv", EXTRINSIC_FIELDS, {"setting"}, ex)
    check_output_csv("fusion.csv", FUSION_FIELDS, {"setting", "scope"}, fu)


def check_output_csv(name, fields, text_fields, expected):
    path = os.path.join(ROOT, "results", name)
    try:
        rows = read_csv(path, fields, text_fields)
        mismatch = close(rows, expected, name)
    except (OSError, ValueError) as exc:
        mismatch = str(exc)
    return check(f"results/{name}: đúng cột và khớp số đo trong results.json", mismatch is None, mismatch or "")


def check_bonus_c(res):
    """Return whether the submitted Bonus C artifacts are ready for replay."""
    from run_all import RELIABILITY_FIELDS  # noqa: PLC0415

    rel = res.get("reliability")
    has_csv = os.path.isfile(os.path.join(ROOT, "results", "reliability.csv"))
    if not has_csv and ("reliability" not in res or rel == {"status": "not_implemented"}):
        print("[INFO] reliability: Bonus C chưa làm — bỏ qua kiểm tra chi tiết")
        return False

    try:
        rows = rel.get("rows")
        valid = (
            rel.get("status") == "ok"
            and isinstance(rows, list) and len(rows) >= 8
            and "false_alarm_clean_easy_held" in rel
            and rel.get("tuned_on_seeds") == [0, 1, 2] and rel.get("reported_on_seeds") == [3, 4]
            and all_finite(rel) and all(0 <= row["held_flagged"] <= 1 for row in rows)
        )
    except (AttributeError, KeyError, TypeError, OverflowError):
        valid = False

    if not check("Bonus C: kết quả có độ nhạy trên seed 3–4 và tỉ lệ báo động giả", valid,
                 "kiểm tra mục reliability trong results.json" if not valid else ""):
        return False
    return check_output_csv("reliability.csv", RELIABILITY_FIELDS, {"condition"}, rows)


def has_q7_measurements(body: str) -> bool:
    calculation = re.search(r"(?im)^[ \t]*(?:[-*][ \t]+)?Kết quả tính tay \(m\):[ \t]*([^\n]*)", body)
    experiment = re.search(r"(?im)^[ \t]*(?:[-*][ \t]+)?Số đo thực nghiệm:[ \t]*([^\n]*)", body)
    if calculation or experiment:
        if not calculation or not experiment or not REPORT_NUMBER.match(calculation[1]):
            return False
    else:
        # The previous template put the result and the CSV readings in one paragraph.
        calculation = re.search(r"≈[ \t]*\d+(?:[.,]\d+)?[ \t]*m\b", body)
        experiment = re.search(r"(?i)Số đo từ [^\n]*extrinsic\.csv[^\n]*5°\):[ \t]*([^\n]*)", body)
        if not calculation or not experiment:
            return False

    # Configuration labels identify the two experiments and are not measurements.
    readings = re.sub(r"\(\s*0[.,][12]\s*m\s*,\s*(?:2|5)(?:[.,]0+)?\s*°\s*\)", "", experiment[1])
    return REPORT_NUMBER.search(readings) is not None


def check_report(explicit: Path | None):
    try:
        text = find_report(Path(ROOT).parents[1], explicit).read_text(encoding="utf-8-sig")
    except (OSError, ValueError) as exc:
        check("báo cáo cá nhân đọc được", False, str(exc))
        return
    required = re.sub(r"^##[ \t]+Bonus \(nếu (?:có|làm)\)[ \t]*\n.*?(?=^#{1,2}[ \t]|\Z)", "",
                      text, flags=re.MULTILINE | re.DOTALL)
    # Older templates offered this optional field before the questions.
    required = required.replace("<điền lệnh khác nếu có>", "")
    questions = "12345678"
    answers = {question: body for question, body in numbered_report_sections(required) if body.strip()}
    missing = [f"Q{question}" for question in questions if question not in answers]
    check("báo cáo cá nhân đủ Q1–Q8", not missing, "thiếu nội dung " + ", ".join(missing) if missing else "")

    without_measurements = []
    for question in questions:
        body = answers.get(question, "")
        if question == "5":
            body = re.split(r"^[ \t]*(?:#{1,6}[ \t]+)?(?:\*\*)?Q5b\b", body,
                            maxsplit=1, flags=re.IGNORECASE | re.MULTILINE)[0]
        body = re.sub(r"(?m)^[ \t]*\d+[.)][ \t]+", "", body)
        has_measurements = has_q7_measurements(body) if question == "7" else REPORT_NUMBER.search(body)
        if not has_measurements:
            without_measurements.append(f"Q{question}")
    detail = "thiếu số đo ở " + ", ".join(without_measurements) if without_measurements else ""
    if "Q7" in without_measurements:
        detail += ". Kiểm tra hai dòng Kết quả tính tay (m) và Số đo thực nghiệm"
    check("báo cáo cá nhân có số đo trong phần trả lời Q1–Q8", not without_measurements, detail)
    check("báo cáo cá nhân không còn ô <điền> trong phần bắt buộc", "<điền" not in required)


def rerun_sweep(submitted) -> bool:
    from run_all import SWEEP_FIELDS, iter_sweep

    timing = {"ms_per_frame", "ms_p50", "ms_p95"}
    message = f"rerun: {len(submitted)} dòng sweep khớp số đo tất định"
    for fresh, recorded in zip(iter_sweep(), submitted, strict=True):
        for field in SWEEP_FIELDS:
            if field not in timing:
                mismatch = close(fresh[field], recorded[field], field)
                if mismatch:
                    config = ", ".join(f"{k}={fresh[k]}" for k in SWEEP_CONFIG)
                    return check(message, False, f"{config}: {mismatch}")
    return check(message, True)


def rerun(res, *, bonus_c=False):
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
    faults = R.run_faults(verbose=False)
    m = close(faults, res["faults"], "faults")
    check("rerun: Q5, số đo lỗi cảm biến khớp", m is None, m or "")
    if all(k in res for k in ("extrinsic", "fusion")):  # deterministic parts only; latency is wall-clock and is not compared
        cache = R.build_cache(verbose=False)
        m = close(R.run_extrinsic(cache, verbose=False, write_results=False)["rows"], res["extrinsic"]["rows"], "extrinsic")
        check("rerun: extrinsic cho cùng kết quả (tất định)", m is None, m or "")
        m = close(R.run_fusion(cache, verbose=False, write_results=False)["rows"], res["fusion"]["rows"], "fusion")
        check("rerun: fusion cho cùng kết quả (tất định)", m is None, m or "")
        if bonus_c:
            label = "Bonus C chạy lại: ngưỡng và độ nhạy cho cùng kết quả"
            try:
                fresh = R.run_reliability(cache, verbose=False, write_results=False)
                mismatch = close(fresh, res["reliability"], "reliability")
            except Exception as exc:
                # Errors in learner-written bonus code belong to the bonus check.
                check(label, False, str(exc))
            else:
                check(label, mismatch is None, mismatch or "")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rerun", action="store_true", help="re-run and compare deterministic outputs, including the full sweep")
    ap.add_argument("--no-tests", action="store_true", help="skip pytest")
    ap.add_argument("--report", type=Path, help="đường dẫn báo cáo riêng khi kiểm bài cũ hoặc bản Coach")
    a = ap.parse_args(argv)
    checks.clear()
    if not a.no_tests:
        run_tests()
    try:
        res = check_results()
        sweep = check_csv(res)
        check_extensions(res)
        can_rerun = a.rerun and res is not None and sweep is not None and all(checks)
        check_report(a.report)
        bonus_c = check_bonus_c(res) if res else False
        if bonus_c and not a.no_tests:
            bonus_c = run_tests(bonus_c=True)
        if can_rerun and rerun_sweep(sweep):
            rerun(res, bonus_c=bonus_c)
    except NotImplementedError as exc:
        check("rerun", False, f"chưa làm {exc}")
    except (AttributeError, KeyError, TypeError, ValueError, OSError) as exc:
        check("cấu trúc bài nộp", False, str(exc))
    n = sum(checks)
    print(f"{n}/{len(checks)} mục PASS")
    return 0 if n == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
