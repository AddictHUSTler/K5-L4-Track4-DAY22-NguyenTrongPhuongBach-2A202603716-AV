# Checkpoint Day 22 · K5 L3L4 · Track 4 · Nhánh AV (khoảng 3 giờ)

Chạy mọi lệnh từ bên trong `av/`, trong môi trường `.venv` của lab. Xem [README](README.md) để biết lệnh chi tiết.

## 0:00–0:10 · Cài đặt

- Tạo `.venv`, cài `requirements.txt`.
- `python -m pytest -q tests/test_reference.py`: 13 test PASS.
- `python -m pytest -q tests/test_todos.py`: các test báo `NotImplementedError`. Đây là trạng thái đúng của starter.

## 0:10–0:50 · Trục toạ độ và mặt đường

- Xong TODO 1. `pytest -k todo1` PASS. Giải thích được vì sao ONCE cần quay π/2 và vì sao phải gói yaw.
- Xong TODO 2. `pytest -k todo2` PASS. Tính được số vòng RANSAC từ công thức N = log(1 − p) / log(1 − w³) với w khoảng 0,22.

## 0:50–1:40 · Gom cụm, hộp, IoU, chấm điểm

- Xong TODO 3, 4, 5, 6. `pytest -k "todo3 or todo4 or todo5 or todo6"` PASS.
- `python run_all.py pipeline --seed 0 --setting easy` chạy được. Đọc được FN theo giai đoạn và FP theo loại.
- Mốc tham khảo (seed 0, easy, cấu hình mặc định): recall khoảng 0,88, precision thấp (dưới 0,1) vì cột và tường không có nhãn.

## 1:40–2:20 · Chiếu camera, sweep, chọn cấu hình

- Xong TODO 7 và TODO 8 (`iou_2d` trong `lidarlab/fusion.py`). `python -m pytest -q` PASS toàn bộ.
- `python run_all.py all` chạy xong (khoảng 1 phút). Có `results.json`, `results/sweep.csv`, `results/extrinsic.csv`, `results/fusion.csv`, `results/reliability.csv`. Chạy riêng: `python run_all.py extrinsic | fusion | latency | reliability`.
- `python run_all.py select`: ghi lại cấu hình chọn trên seed 0–2 và số đo trên seed 3–4 cho easy và hard.
- Tuỳ chọn: `python run_all.py viewer` và mở `viewer/realdata.html`.

## 2:20–3:00 · Báo cáo và kiểm tra

- Chép `report_template.md` thành `report.md`, trả lời các câu hỏi (Q1–Q6, Q5b, Q7, Q8) bằng số đo.
- `python verify.py --rerun`: tất cả mục PASS.
- Kiểm tra danh sách file theo [SUBMISSION.md](SUBMISSION.md). Không thêm dữ liệu VinFast hay ảnh vẽ từ đó (ảnh `guide/assets/vf-*.png` có sẵn thì giữ nguyên).
- Bonus (nếu còn thời gian hoặc làm sau buổi): dữ liệu thật hoặc tiêu chí L-shape khác.
