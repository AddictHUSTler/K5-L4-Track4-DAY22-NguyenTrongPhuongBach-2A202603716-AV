# Rubric Day 22 · Nhận thức 3D từ LiDAR · Nhánh AV

| Điểm | Tiêu chí và bằng chứng |
|---|---|
| 30 | Các TODO 1–8 trong mã nộp qua `tests/test_todos.py` (chạy `python -m pytest -q` trong `av/`). Mỗi TODO khoảng 3–4 điểm theo số test của nó. TODO 8 là `iou_2d` (IoU hộp ảnh 2D) cho bước hợp nhất camera và LiDAR. |
| 15 | `results.json`, `results/sweep.csv`, `results/extrinsic.csv` và `results/fusion.csv` do mã nộp sinh ra bằng `python run_all.py all`. Dùng `python verify.py --rerun` để đối chiếu kết quả tất định, gồm 180 dòng sweep. Nếu làm Bonus C, kiểm thêm `results/reliability.csv`. |
| 15 | Sweep đầy đủ trên dữ liệu tổng hợp: ngưỡng mặt đường × khoảng cách gom cụm, grid và DBSCAN, seed 0–4, easy và hard. Báo cáo nêu cấu hình chọn trên seed 0–2 và số đo của nó trên seed 3–4 (và trên dữ liệu thật nếu có). |
| 40 | `report.md` trả lời Q1–Q8, mỗi câu 5 điểm. Dẫn số từ `results.json` và `results/*.csv`. **Q7** có phép tính tay cho yaw 2° ở 30 m và so với `results/extrinsic.csv`. **Q8** nêu precision và recall trước/sau hợp nhất trong tầm nhìn camera từ `results/fusion.csv` và độ trễ p50/p95 từ `results.json`. Q5b thuộc Bonus C. |
| **100** | **Tổng phần bắt buộc** |
| +10 | Bonus (chọn một, tối đa +10): (A) chạy trên một chuỗi ONCE-style thật (VinFast theo NDA hoặc ONCE công khai) và so với dữ liệu tổng hợp, chỉ ghi số tổng hợp; (B) cài tiêu chí L-shape `"variance"` / `"area"` và so mean IoU với `"closeness"`; (C) cài `reliability_flag` (`lidarlab/reliability.py`), trả lời thêm Q5b trong báo cáo, chọn ngưỡng trên seed 0–2 và báo tỉ lệ cờ trên seed 3–4, gồm cả báo động giả trên dữ liệu sạch; (D) dùng `lidarlab/occupancy.py` dựng lưới chiếm dụng và so ô bị chiếm với nhãn. |

## Chọn cấu hình

- Chọn cấu hình bằng seed 0–2 (dev). Báo cáo số đo cuối trên seed 3–4 (held-out). `python run_all.py select` làm đúng việc này với tiêu chí F1; dùng tiêu chí khác thì ghi rõ.
- Với dữ liệu thật: nếu chọn tham số trên chính các khung hình đem báo cáo, phải ghi rõ điều đó trong báo cáo.
- Coach đối chiếu số đo và nội dung Q1–Q8 với kết quả. Checker kiểm tệp và ô trống trong phần bắt buộc. Lệnh `--rerun` chạy lại các bước tất định; độ trễ chỉ đối chiếu trong cùng lượt chạy vì phụ thuộc máy.

**Trần 60 điểm** nếu một trong hai điều sau xảy ra:

1. Số P / R / mean IoU trong báo cáo không khớp với số do `python verify.py --rerun` chạy lại (sai quá 0,005 sau khi làm tròn như trong báo cáo), hoặc `verify.py --rerun` báo FAIL ở bước rerun.
2. Cấu hình được chọn bằng số đo của seed 3–4 (hoặc bằng nhãn của chính các khung hình thật đem báo cáo) mà báo cáo không nói rõ.
