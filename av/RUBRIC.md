# Rubric Day 22 · Nhận thức 3D từ LiDAR · Nhánh AV

| Điểm | Tiêu chí và bằng chứng |
|---|---|
| 30 | Các TODO 1–7 trong mã nộp qua `tests/test_todos.py` (chạy `python -m pytest -q` trong `av/`). Mỗi TODO khoảng 4–5 điểm theo số test của nó. |
| 15 | `results.json` và `results/sweep.csv` do mã nộp sinh ra bằng `python run_all.py all`, qua `python verify.py --rerun`. |
| 15 | Sweep đầy đủ trên dữ liệu tổng hợp: ngưỡng mặt đường × khoảng cách gom cụm, grid và DBSCAN, seed 0–4, easy và hard. Báo cáo nêu cấu hình chọn trên seed 0–2 và số đo của nó trên seed 3–4 (và trên dữ liệu thật nếu có). |
| 40 | `report.md` trả lời sáu câu hỏi trong README bằng số đo từ `results.json` / `sweep.csv`: giai đoạn gây lỗi, tác động tham số, grid và DBSCAN, L-shape và AABB, lỗi cảm biến; đề xuất một cấu hình và nêu một rủi ro còn lại. |
| **100** | **Tổng phần bắt buộc** |
| +10 | Bonus: chạy trên một chuỗi ONCE-style thật (VinFast theo NDA hoặc ONCE công khai) và so với dữ liệu tổng hợp, chỉ ghi số tổng hợp; **hoặc** cài tiêu chí L-shape `"variance"` / `"area"` và so mean IoU với `"closeness"`. |

## Chọn cấu hình

- Chọn cấu hình bằng seed 0–2 (dev). Báo cáo số đo cuối trên seed 3–4 (held-out). `python run_all.py select` làm đúng việc này với tiêu chí F1; dùng tiêu chí khác thì ghi rõ.
- Với dữ liệu thật: nếu chọn tham số trên chính các khung hình đem báo cáo, phải ghi rõ điều đó trong báo cáo.
- Coach chấm quy trình chọn dựa trên cấu hình và số đo ghi trong báo cáo. `verify.py` kiểm schema, các lượt chạy bắt buộc và chạy lại các bước tất định.

**Trần 60 điểm** nếu một trong hai điều sau xảy ra:

1. Số P / R / mean IoU trong báo cáo không khớp với số do `python verify.py --rerun` chạy lại (sai quá 0,005 sau khi làm tròn như trong báo cáo), hoặc `verify.py --rerun` báo FAIL ở bước rerun.
2. Cấu hình được chọn bằng số đo của seed 3–4 (hoặc bằng nhãn của chính các khung hình thật đem báo cáo) mà báo cáo không nói rõ.
