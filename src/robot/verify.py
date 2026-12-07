"""Kiểm tra bài nộp Day 22: test TODO, kết quả và báo cáo trong report/individual/.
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
sys.path.insert(0, str(HERE.parent))
from day22_submission import find_report, numbered_report_sections  # noqa: E402
from run_all import (HELD_OUT_SEEDS, SPARSE_FIELDS, STEREO_FIELDS, SWEEP_EPS, SWEEP_FIELDS,  # noqa: E402
                     SWEEP_SEEDS, SWEEP_THRESHOLDS, TUM_FIELDS)

TOLERANCE = 1e-4
SECTIONS = ("depth", "ground_default_heldout", "ground_tuned_heldout", "sweep", "sparse_align", "stereo", "tum")
EXTRA_CSV = {
    "sparse_sweep.csv": (SPARSE_FIELDS, 40, {"predictor", "align"}),
    "stereo_sweep.csv": (STEREO_FIELDS, 60, set()),
    "tum.csv": (TUM_FIELDS, 48, {"frame", "method"}),
}
# OpenCV interpolation and SGBM vary slightly across platforms.
# Allow only observed metric drift; keep input identifiers and sweep configurations exact.
IMAGE_METRIC_TOLERANCE = {"xyz_p95_m": 0.005, "rmse": 0.003, "xyz_median_m": 0.001,
                          "abs_rel": 0.001, "delta1": 0.001, "coverage": 0.001}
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


def check_result_types(data, paths, types, description):
    for path in paths:
        value = data
        for key in path.split("."):
            if not isinstance(value, dict) or key not in value:
                raise ValueError(f"thiếu hoặc sai cấu trúc mục {path}")
            value = value[key]
        if type(value) not in types:
            raise ValueError(f"mục {path} phải là {description}")


def read_results(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON không hợp lệ ở dòng {exc.lineno}, cột {exc.colno}") from exc
    if not isinstance(data, dict):
        raise ValueError("giá trị gốc phải là một đối tượng JSON")
    if data.get("schema") != 1 or data.get("lab") != "day22-3d-perception":
        raise ValueError("schema/lab không đúng")
    missing = [key for key in SECTIONS if key not in data]
    if missing:
        raise ValueError("thiếu mục " + ", ".join(missing))
    check_result_types(data, SECTIONS, (dict,), "một đối tượng JSON")
    check_result_types(
        data, ("depth.predictors.noisy.rows", "depth.predictors.relative.rows",
               "ground_default_heldout.settings", "ground_default_heldout.summary",
               "ground_tuned_heldout.settings", "ground_tuned_heldout.summary",
               "stereo.best_heldout"), (dict,), "một đối tượng JSON")
    check_result_types(data, ("depth.roundtrip_max_error_m", "tum.frames"), (int, float), "một số")
    check_result_types(data, ("sparse_align.table", "tum.table"), (list,), "một mảng JSON")
    for name in ("sparse_align", "tum"):
        for index, row in enumerate(data[name]["table"]):
            if not isinstance(row, dict):
                raise ValueError(f"mục {name}.table[{index}] phải là một đối tượng JSON")
    bad = [p for p, v in numbers(data) if not math.isfinite(v)]
    if bad:
        raise ValueError("có số không hữu hạn: " + ", ".join(bad[:3]))
    return data


def read_csv(path, fields, text_fields=()):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != fields:
            raise ValueError(f"cột của {path.name} không đúng")
        rows = list(reader)
    for line, row in enumerate(rows, 2):
        if None in row or any(value is None or not value.strip() for value in row.values()):
            raise ValueError(f"dòng {line} sai số cột hoặc thiếu giá trị")
        for key, value in row.items():
            if key not in text_fields:
                if not math.isfinite(float(value)):
                    raise ValueError(f"dòng {line}: số không hữu hạn ở cột {key}")
                row[key] = float(value)
    return rows


def compare_json(a, b):
    a = {p: v for p, v in numbers({k: v for k, v in a.items() if k != "environment"})}
    b = {p: v for p, v in numbers({k: v for k, v in b.items() if k != "environment"})}
    if a.keys() != b.keys():
        return f"cấu trúc khác ({len(a.keys() ^ b.keys())} khoá lệch)"
    diff = []
    for path, value in a.items():
        section, _, metric = path.rpartition(".")
        tolerance = (IMAGE_METRIC_TOLERANCE.get(metric, TOLERANCE)
                     if section.startswith(("stereo.", "tum.")) else TOLERANCE)
        if abs(value - b[path]) > tolerance:
            diff.append((path, value, b[path]))
    return "; ".join(f"{p}: nộp {x} vs chạy lại {y}" for p, x, y in diff[:3]) + (
        f" (+{len(diff) - 3} chỗ khác)" if len(diff) > 3 else "")


def compare_csv(a, b, fields, metric_fields, tolerances):
    if len(a) != len(b):
        return f"số dòng {len(a)} vs {len(b)}"
    diff = [f"dòng {i + 2} cột {k}: {x[k]} vs {y[k]}" for i, (x, y) in enumerate(zip(a, b))
            for k in fields if (abs(x[k] - y[k]) > tolerances.get(k, TOLERANCE)
                                if k in metric_fields else x[k] != y[k])]
    return "; ".join(diff[:3]) + (f" (+{len(diff) - 3} chỗ khác)" if len(diff) > 3 else "")


def incomplete_report_questions(report):
    complete = set()
    for question, body in numbered_report_sections(report):
        # The old template used blank table cells instead of fill markers.
        blank_cell = re.search(r"^[ \t]*\|.+\|[ \t]*\|", body, flags=re.MULTILINE)
        has_number = re.search(r"\b\d+(?:[.,]\d+)?\b", body)
        if "<điền" not in body and not blank_cell and has_number:
            complete.add(question)
    return [number for number in "123456" if number not in complete]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rerun", action="store_true", help="chạy lại run_all.py all vào thư mục tạm và so số")
    parser.add_argument("--report", type=Path, help="đường dẫn báo cáo riêng khi kiểm bài cũ hoặc bản Coach")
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
    except OSError as exc:
        item("results.json", False, str(exc))
    except (ValueError, OverflowError) as exc:
        item("results.json sai cấu trúc hoặc số liệu", False, f"{exc}. Tạo lại bằng python run_all.py all")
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
        item("Bước 2c · Stereo SGBM chọn trên seed tuning, báo trên seed giữ lại",
             st.get("held_out_seeds") == list(HELD_OUT_SEEDS) and "best_heldout" in st
             and st.get("rows") == 60)
        tm = results["tum"]
        item("Bước 2d · TUM thật đủ 3 mật độ × 2 cách nội suy", tm.get("frames", 0) >= 4 and len(tm.get("table", [])) >= 6)

    sweep = None
    try:
        sweep = read_csv(HERE / "results" / "sweep.csv", SWEEP_FIELDS)
    except FileNotFoundError:
        item("results/sweep.csv", False, "chưa có file; chạy python run_all.py all")
    except (OSError, ValueError) as exc:
        item("results/sweep.csv", False, str(exc))
    else:
        grid = {(r["threshold"], r["eps"], r["seed"]) for r in sweep}
        expected = {(t, e, s) for t in SWEEP_THRESHOLDS for e in SWEEP_EPS for s in SWEEP_SEEDS}
        item(f"Bước 4: sweep đủ {len(expected)} dòng (lưới × seed tuning {list(SWEEP_SEEDS)})",
             len(sweep) == len(expected) and grid == expected, f"có {len(sweep)} dòng, thiếu {len(expected - grid)} ô")

    extra_rows = {}
    for name, (fields, expected_rows, text_fields) in EXTRA_CSV.items():
        try:
            rows = read_csv(HERE / "results" / name, fields, text_fields)
        except (OSError, ValueError) as exc:
            item(f"results/{name} đọc được và đúng cột", False, str(exc))
        else:
            item(f"results/{name} có đủ {expected_rows} dòng", len(rows) == expected_rows, f"có {len(rows)} dòng")
            extra_rows[name] = rows

    try:
        report = find_report(HERE.parents[1], args.report).read_text(encoding="utf-8-sig")
    except (OSError, ValueError) as exc:
        item("báo cáo cá nhân đọc được", False, str(exc))
    else:
        missing = incomplete_report_questions(report)
        item("báo cáo cá nhân đủ 6 câu có số đo", not missing,
             "thiếu câu, thiếu số đo hoặc còn ô trống ở câu " + ", ".join(missing) if missing else "")

    if args.rerun:
        with tempfile.TemporaryDirectory() as folder:
            process = subprocess.run([sys.executable, "-X", "utf8", str(HERE / "run_all.py"), "all", "--out", folder],
                                     cwd=HERE, capture_output=True, encoding="utf-8", errors="replace")
            if process.returncode:
                message = (process.stderr.strip().splitlines() or ["không có chi tiết"])[-1]
                item("chạy lại run_all.py all", False, message)
            else:
                if results is not None:
                    try:
                        fresh_results = read_results(Path(folder) / "results.json")
                    except (OSError, ValueError, OverflowError) as exc:
                        item("chạy lại: results.json đọc được và đúng cấu trúc", False, str(exc))
                    else:
                        mismatch = compare_json(results, fresh_results)
                        item("chạy lại: results.json khớp trong dung sai", not mismatch, mismatch)
                if sweep is not None:
                    fresh = read_csv(Path(folder) / "results" / "sweep.csv", SWEEP_FIELDS)
                    metrics = {"ground_recall", "object_points_lost", "low_obstacle_points_lost",
                               "precision", "recall", "mean_iou"}
                    mismatch = compare_csv(sweep, fresh, SWEEP_FIELDS, metrics, {})
                    item("chạy lại: sweep.csv khớp (sai lệch ≤ 1e-4)", not mismatch, mismatch)
                for name, rows in extra_rows.items():
                    fields, _, text_fields = EXTRA_CSV[name]
                    fresh = read_csv(Path(folder) / "results" / name, fields, text_fields)
                    metric_start = {"sparse_sweep.csv": 5, "stereo_sweep.csv": 3, "tum.csv": 4}[name]
                    tolerances = {} if name == "sparse_sweep.csv" else IMAGE_METRIC_TOLERANCE
                    mismatch = compare_csv(rows, fresh, fields, fields[metric_start:], tolerances)
                    item(f"chạy lại: results/{name} khớp trong dung sai", not mismatch, mismatch)

    print(f"\n{sum(checks)}/{len(checks)} mục PASS. Nội dung báo cáo do giảng viên chấm.")
    return 0 if all(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
