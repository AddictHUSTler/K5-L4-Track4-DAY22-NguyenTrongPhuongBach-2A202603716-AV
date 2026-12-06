# Checkpoint Day 22 · Nhánh Robot (3 giờ)

**K5 L3L4 · Track 4 · Day 22 · Bài nộp cá nhân.** Mọi lệnh chạy trong thư mục `robot/`.

## Bước 0 · Cài đặt (0:00–0:10)

- `python tests/test_todos.py` chạy được: 5 test phần có sẵn PASS, 8 test TODO báo `NotImplementedError`.

## Bước 1 · Camera (0:10–0:40)

- `test_todo1_*`, `test_todo2_*` và `test_todo1_todo2_roundtrip_on_render` PASS.
- `python run_all.py depth --seed 0` in sai số round-trip bằng 0 (hoặc < 1e-4 m).

## Bước 2 · Depth metrics (0:40–1:15)

- `test_todo3_depth_metrics`, `test_todo4_fit_scale_shift` PASS.
- Bảng depth: predictor `noisy` hàng `median` có AbsRel khoảng 0,04. Predictor `relative` hàng `lsq_disparity` tốt hơn hẳn `median`.

## Bước 3 · LiDAR (1:15–2:00)

- Cả 13 test PASS.
- `python run_all.py ground --seeds 5 6 7 8 9` chạy xong. Recall cao (khoảng 0,8), precision thấp, số box mỗi khung lớn hơn nhiều so với số box nhãn.

## Bước 4 · Quét tham số (2:00–2:30)

- `python run_all.py all` tạo `results.json` và `results/sweep.csv` (60 dòng).
- Đã chọn thiết lập trên seed 0–4 và xem cột `low_obstacle_points_lost` trước khi chốt.

## Bước 5 · Báo cáo (2:30–3:00)

- `report.md` trả lời đủ 5 câu bằng số của bài.
- `python verify.py --rerun` mọi mục PASS.
