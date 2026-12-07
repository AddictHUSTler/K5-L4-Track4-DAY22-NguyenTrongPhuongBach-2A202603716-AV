# Checkpoint Day 22 · Track 4

Bài cá nhân, khoảng 3 giờ. Theo các mốc của nhánh đã chọn.

## Robot

Chạy các lệnh trong `src/robot/` bằng môi trường của nhánh. Xem [hướng dẫn Robot](src/robot/README.md).

### Bước 0 · Cài đặt (0:00–0:10)

- `python tests/test_todos.py` chạy được: 7 test phần có sẵn PASS, 10 test TODO báo `NotImplementedError`.

### Bước 1 · Camera (0:10–0:35)

- `python -m pytest -q tests/test_todos.py -k "todo1 or todo2"` qua cả ba test camera, gồm test chiếu ngược rồi chiếu xuôi.

### Bước 2 · Depth metrics (0:35–1:05)

- `test_todo3_depth_metrics`, `test_todo4_fit_scale_shift`, `test_todo8_xyz_error` PASS.
- `python run_all.py depth --seed 0` in sai số round-trip bằng 0 hoặc nhỏ hơn 1e-4 m và bảng điểm depth.
- Bảng depth: predictor `noisy` hàng `median` có AbsRel khoảng 0,04. Predictor `relative` hàng `lsq_disparity` tốt hơn hẳn `median`.

- `python run_all.py sparse`: ở 1,9 % pixel, AbsRel vẫn gần bằng hàng `gt_dense`.

### Bước 2c–2d · Stereo và TUM (1:05–1:25)

- `test_todo9_disparity_to_depth` PASS.
- `python run_all.py stereo`: cấu hình chọn có độ phủ khoảng 0,89 và AbsRel khoảng 0,04 trên seed 5–9; ảnh không kết cấu có `xyz_p95_m` vài mét.
- `python run_all.py tum`: 8 khung, ở 10 % điểm AbsRel dưới 0,011.

### Bước 3 · LiDAR (1:25–2:05)

- Cả 17 test PASS.
- `python run_all.py ground --seeds 5 6 7 8 9` chạy xong. Recall cao (khoảng 0,8), precision thấp, số box mỗi khung lớn hơn nhiều so với số box nhãn.

### Bước 4 · Quét tham số (2:05–2:30)

- `python run_all.py all` tạo `results.json`, `results/sweep.csv` (60 dòng), `sparse_sweep.csv`, `stereo_sweep.csv`, `tum.csv`.
- Đã chọn thiết lập trên seed 0–4 và xem cột `low_obstacle_points_lost` trước khi chốt.

### Bước 5 · Báo cáo (2:30–3:00)

- Báo cáo cá nhân trả lời đủ 6 câu bằng số của bài.
- `python verify.py --rerun` mọi mục PASS.
- Kiểm tra danh sách file theo [SUBMISSION.md](SUBMISSION.md), rồi nộp URL fork public qua LMS, mục Day 22.

## AV

Chạy các lệnh trong `src/av/` bằng môi trường của nhánh. Xem [hướng dẫn AV](src/av/README.md).

### 0:00–0:10 · Cài đặt

- Tạo `.venv`, cài `requirements.txt`.
- `python -m pytest -q tests/test_reference.py`: 13 test PASS.
- `python -m pytest -q tests/test_todos.py`: các test báo `NotImplementedError`. Đây là trạng thái đúng của starter.

### 0:10–0:50 · Trục toạ độ và mặt đường

- Xong TODO 1. `python -m pytest -k todo1` PASS. Giải thích được vì sao ONCE cần quay π/2 và vì sao phải gói yaw.
- Xong TODO 2. `python -m pytest -k todo2` PASS. Tính được số vòng RANSAC từ công thức N = log(1 − p) / log(1 − w³) với w khoảng 0,22.

### 0:50–1:40 · Gom cụm, hộp, IoU, chấm điểm

- Xong TODO 3, 4, 5, 6. `python -m pytest -k "todo3 or todo4 or todo5 or todo6"` PASS.
- `python run_all.py pipeline --seed 0 --setting easy` chạy được. Đọc được FN theo giai đoạn và FP theo loại.
- Mốc tham khảo (seed 0, easy, cấu hình mặc định): recall khoảng 0,88, precision thấp (dưới 0,1) vì cột và tường không có nhãn.

### 1:40–2:20 · Chiếu camera, sweep, chọn cấu hình

- Xong TODO 7 và TODO 8 (`iou_2d` trong `lidarlab/fusion.py`). `python -m pytest -q` chạy không có test lỗi. Test Bonus C có thể báo `skipped` nếu chưa làm bonus.
- `python run_all.py all` tạo `results.json`, `results/sweep.csv`, `results/extrinsic.csv` và `results/fusion.csv`. Lệnh có thể mất vài phút. Nếu làm Bonus C, chạy thêm `python run_all.py reliability` để tạo `results/reliability.csv`.
- `python run_all.py select`: ghi lại cấu hình chọn trên seed 0–2 và số đo trên seed 3–4 cho easy và hard.
- Tuỳ chọn: `python run_all.py viewer` và mở `viewer/realdata.html`.

### 2:20–3:00 · Báo cáo và kiểm tra

- Chép mẫu AV thành báo cáo cá nhân theo [hướng dẫn nộp](SUBMISSION.md#báo-cáo-cá-nhân) và trả lời Q1–Q8 bằng số đo. Giữ Q5b nếu làm Bonus C.
- `python verify.py --rerun`: tất cả mục PASS, gồm đối chiếu 180 dòng sweep và số đo lỗi cảm biến cho Q5. Dành vài phút cho lượt chạy này.
- Kiểm tra danh sách file theo [SUBMISSION.md](SUBMISSION.md), rồi nộp URL fork public qua LMS, mục Day 22.
- Nếu làm bonus, chọn một trong [bốn lựa chọn](src/av/README.md#bonus-10).
