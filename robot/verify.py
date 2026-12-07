"""Kiểm tra bài nộp Day 22: test TODO, results.json, results/*.csv, report.md.
Thêm --rerun để chạy lại toàn bộ `run_all.py all` vào thư mục tạm và so số."""
import argparse
import csv
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run_all import HELD_OUT_SEEDS, SWEEP_EPS, SWEEP_FIELDS, SWEEP_SEEDS, SWEEP_THRESHOLDS  # noqa: E402

TOLERANCE = 1e-4
SECTIONS = ("depth", "ground_default_heldout", "ground_tuned_heldout", "sweep", "sparse_align", "stereo", "tum")
EXTRA_CSV = ("sparse_sweep.csv", "stereo_sweep.csv", "tum.csv")
SUMMARY_KEYS = ("precision", "recall", "f1", "mean_iou", "ground_recall", "object_points_lost",
                "low_obstacle_points_lost")


def numbers(obj, path=""):
    """Yield (path, value) for every number in a JSON tree (bool excluded)."""
    if isinstance(obj, dict):
        for key, value in obj.items():
            yield from numbers(value, f"{path}.{key}" if path else str(key))
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            yield from numbers(value, f"{path}[{i}]")
    elif isinstance(obj, (int, float)) and not isinstance(obj, bool):
        yield path, obj


def read_results(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != 1 or data.get("lab") != "day22-3d-perception":
        raise ValueError("schema/lab không đúng; tạo lại bằng python run_all.py all")
    missing = [key for key in SECTIONS if key not in data]
    if missing:
        raise ValueError("thiếu mục " + ", ".join(missing))
    bad = [p for p, v in numbers(data) if not math.isfinite(v)]
    if bad:
        raise ValueError("có số không hữu hạn: " + ", ".join(bad[:3]))
    return data


def read_sweep(path):
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != SWEEP_FIELDS:
            raise ValueError("cột của sweep.csv không đúng")
        rows = list(reader)
    for row in rows:
        for key, value in row.items():
            if value is None or not math.isfinite(float(value)):
                raise ValueError(f"giá trị không hợp lệ ở cột {key}")
    return rows


def compare_json(a, b):
    a = {p: v for p, v in numbers({k: v for k, v in a.items() if k != "environment"})}
    b = {p: v for p, v in numbers({k: v for k, v in b.items() if k != "environment"})}
    if a.keys() != b.keys():
        return f"cấu trúc khác ({len(a.keys() ^ b.keys())} khoá lệch)"
    diff = [(p, a[p], b[p]) for p in a if abs(a[p] - b[p]) > TOLERANCE]
    return "; ".join(f"{p}: nộp {x} vs chạy lại {y}" for p, x, y in diff[:3]) + (
        f" (+{len(diff) - 3} chỗ khác)" if len(diff) > 3 else "")


def compare_sweep(a, b):
    if len(a) != len(b):
        return f"số dòng {len(a)} vs {len(b)}"
    diff = [f"dòng {i + 2} cột {k}: {x[k]} vs {y[k]}" for i, (x, y) in enumerate(zip(a, b))
            for k in SWEEP_FIELDS if abs(float(x[k]) - float(y[k])) > TOLERANCE]
    return "; ".join(diff[:3]) + (f" (+{len(diff) - 3} chỗ khác)" if len(diff) > 3 else "")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rerun", action="store_true", help="chạy lại run_all.py all (khoảng vài giây) và so số")
    args = parser.parse_args()

    checks = []

    def item(name, ok, why=""):
        checks.append(bool(ok))
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f": {why}" if why else ""))

    process = subprocess.run([sys.executable, "-X", "utf8", str(HERE / "tests" / "test_todos.py")],
                             cwd=HERE, capture_output=True, encoding="utf-8", errors="replace")
    failures = [line for line in process.stdout.splitlines() if line.startswith("FAIL")]
    diagnostic = (process.stderr.strip().splitlines() or ["lỗi khi chạy test"])[-1]
    item("TODO 1-9 (tests/test_todos.py)", process.returncode == 0,
         " | ".join(failures) or diagnostic if process.returncode else "")

    results = None
    try:
        results = read_results(HERE / "results.json")
    except FileNotFoundError:
        item("results.json", False, "chưa có file; chạy python run_all.py all")
    except (OSError, ValueError) as exc:
        item("results.json", False, str(exc))
    else:
        item("results.json: đúng schema, mọi số hữu hạn", True)
        depth = results["depth"]
        error = depth.get("roundtrip_max_error_m", math.inf)
        item("Bước 1: backproject → project khớp depth (sai số < 1e-4 m)", error < 1e-4, f"sai số {error}")
        predictors = depth.get("predictors", {})
        rows_needed = {"none", "median", "lsq_depth", "lsq_disparity"}
        ok = all(name in predictors and rows_needed <= set(predictors[name]["rows"]) for name in ("noisy", "relative"))
        item("Bước 2: đủ 4 cách căn chỉnh cho predictor noisy và relative", ok)
        for key in ("ground_default_heldout", "ground_tuned_heldout"):
            block = results[key]
            seeds = block.get("settings", {}).get("seeds")
            missing = [k for k in SUMMARY_KEYS if k not in block.get("summary", {})]
            item(f"Bước 3-4: {key} trên seed giữ lại {list(HELD_OUT_SEEDS)}",
                 seeds == list(HELD_OUT_SEEDS) and not missing,
                 f"seeds={seeds}" + (", thiếu " + ", ".join(missing) if missing else ""))
        ok = all("xyz_after_lsq" in predictors.get(n, {}) for n in ("noisy", "relative"))
        item("Bước 2: có sai số XYZ (m) sau căn chỉnh (TODO 8)", ok)
        table = results["sparse_align"].get("table", [])
        item("Bước 2b: căn bằng điểm thưa đủ 3 mật độ × 2 predictor",
             sum(r.get("align") == "sparse" for r in table) == 6)
        st = results["stereo"]
        item("Bước 5: stereo SGBM chọn trên seed tuning, báo trên seed giữ lại",
             st.get("held_out_seeds") == list(HELD_OUT_SEEDS) and "best_heldout" in st
             and st.get("rows") == 60)
        tm = results["tum"]
        item("Bước 6: TUM thật đủ 3 mật độ × 2 cách nội suy", tm.get("frames", 0) >= 4 and len(tm.get("table", [])) >= 6)

    sweep = None
    try:
        sweep = read_sweep(HERE / "results" / "sweep.csv")
    except FileNotFoundError:
        item("results/sweep.csv", False, "chưa có file; chạy python run_all.py all")
    except (OSError, ValueError) as exc:
        item("results/sweep.csv", False, str(exc))
    else:
        grid = {(float(r["threshold"]), float(r["eps"]), int(float(r["seed"]))) for r in sweep}
        expected = {(t, e, s) for t in SWEEP_THRESHOLDS for e in SWEEP_EPS for s in SWEEP_SEEDS}
        item(f"Bước 4: sweep đủ {len(expected)} dòng (lưới × seed tuning {list(SWEEP_SEEDS)})",
             len(sweep) == len(expected) and grid == expected, f"có {len(sweep)} dòng, thiếu {len(expected - grid)} ô")

    try:
        report = (HERE / "report.md").read_text(encoding="utf-8")
    except FileNotFoundError:
        item("report.md có số đo", False, "chưa có report.md (chép report_template.md)")
    except (OSError, UnicodeError) as exc:
        item("report.md có số đo", False, f"không đọc được báo cáo ({exc})")
    else:
        count = len(re.findall(r"\d+\.\d+", report))
        item("report.md có số đo", count >= 8, "" if count >= 8 else f"mới có {count} số thập phân, cần ≥ 8")

    if args.rerun:
        with tempfile.TemporaryDirectory() as folder:
            process = subprocess.run([sys.executable, "-X", "utf8", str(HERE / "run_all.py"), "all", "--out", folder],
                                     cwd=HERE, capture_output=True, encoding="utf-8", errors="replace")
            if process.returncode:
                message = (process.stderr.strip().splitlines() or ["không có chi tiết"])[-1]
                item("chạy lại run_all.py all", False, message)
            else:
                if results is not None:
                    mismatch = compare_json(results, read_results(Path(folder) / "results.json"))
                    item("chạy lại: results.json khớp (sai lệch ≤ 1e-4)", not mismatch, mismatch)
                if sweep is not None:
                    mismatch = compare_sweep(sweep, read_sweep(Path(folder) / "results" / "sweep.csv"))
                    item("chạy lại: sweep.csv khớp (sai lệch ≤ 1e-4)", not mismatch, mismatch)
                for name in EXTRA_CSV:
                    mine, fresh = HERE / "results" / name, Path(folder) / "results" / name
                    same = mine.exists() and mine.read_text(encoding="utf-8") == fresh.read_text(encoding="utf-8")
                    item(f"chạy lại: results/{name} khớp", same, "" if same else "thiếu hoặc khác số")

    print(f"\n{sum(checks)}/{len(checks)} mục PASS. Nội dung báo cáo do giảng viên chấm.")
    return 0 if all(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
