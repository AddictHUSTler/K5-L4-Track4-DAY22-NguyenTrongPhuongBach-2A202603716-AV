# Rubric Day 22 · Track 4

Chấm nhánh học viên đã chọn. Điểm tối đa gồm 100 điểm bắt buộc và 10 điểm bonus.

## Robot

**K5 L3L4 · Track 4 · Day 22 · Bài nộp cá nhân.** Điền đủ sáu mục đánh số trong [mẫu báo cáo](report/individual/robot_template.md), rồi chạy `python verify.py --rerun` trong `src/robot/` trước khi nộp. Coach đối chiếu lời giải thích và số đo trong báo cáo.

| Hạng mục | Điểm | Cách chấm |
|---|---:|---|
| TODO 1–9 qua `tests/test_todos.py` | 30 | TODO 1–2 (camera) 7 điểm, TODO 3–4 và 8 (depth metrics, sai số XYZ) 10 điểm, TODO 9 (stereo) 3 điểm, TODO 5–7 (LiDAR) 10 điểm. Mỗi test TODO hỏng trừ phần điểm của TODO đó |
| `results.json` và `results/*.csv` (sweep, sparse_sweep, stereo_sweep, tum) qua `python verify.py --rerun` | 15 | Đủ mục, số hữu hạn và khớp bản chạy lại. Dung sai tuyệt đối mặc định là 1e-4. Riêng số đo stereo/TUM, dung sai là 0,005 m cho XYZ p95, 0,003 m cho RMSE và 0,001 cho các chỉ số ảnh còn lại, để tính đến sai khác OpenCV giữa các máy. File sửa tay hoặc lệch quá dung sai nhận 0 điểm mục này. |
| Quét tham số và chọn thiết lập | 15 | Sweep đủ 60 dòng (6). Thiết lập LiDAR chọn trên seed 0–4, số cuối báo trên seed 5–9, có lý do đánh đổi (6). Nêu mật độ điểm thưa tối thiểu chấp nhận được và cấu hình SGBM, đều có lý do (3) |
| Báo cáo `report/individual/MSSV_HoTen.md` | 40 | Câu 1–4 × 7 điểm, câu 5–6 × 6 điểm. Mỗi câu: dùng đúng số của bài, giải thích đúng cơ chế, kết luận rõ ràng |
| **Tổng** | **100** | |
| Bonus | +10 | Một trong hai: (A) chấm mô hình HF relative và metric, chạy `tum --predictor hf`, giải thích khác biệt; (B) chạy KITTI hoặc VinFast ≥ 20 khung và so với khung tổng hợp. Tối đa 110 điểm gồm cả bonus. |

### Đối chiếu cấu hình LiDAR

- Với cấu hình mặc định, đối chiếu `ground_default_heldout`. Với cấu hình F1 cao nhất trên tập tuning, đối chiếu `ground_tuned_heldout`. Cả hai mục nằm trong `results.json`.
- Với cấu hình tự chọn, lấy `threshold` và `eps` ở câu 6. Coach chạy lại lệnh `run_all.py ground` trên seed 5–9 với đúng cặp này, rồi đối chiếu `summary` với `results/ground_choice.json` và số trong báo cáo.

**Trần 60 điểm** nếu số trong báo cáo không khớp với lượt chạy lại của cấu hình đã báo, hoặc nếu chọn thiết lập bằng seed giữ lại 5–9 (hoặc báo số trên seed 0–4 như kết quả cuối) mà không nói rõ.

## AV

| Điểm | Tiêu chí và bằng chứng |
|---|---|
| 30 | Các TODO 1–8 trong mã nộp. Chạy `python -m pytest -q tests/test_todos.py` trong `src/av/`. Mỗi TODO khoảng 3–4 điểm theo số test của nó. TODO 8 là `iou_2d` (IoU hộp ảnh 2D) cho bước hợp nhất camera và LiDAR. |
| 15 | `results.json`, `results/sweep.csv`, `results/extrinsic.csv` và `results/fusion.csv` do mã nộp sinh ra bằng `python run_all.py all`. Dùng `python verify.py --rerun` để đối chiếu kết quả tất định, gồm 180 dòng sweep và `results.json["faults"]` cho Q5. |
| 15 | Sweep đầy đủ trên dữ liệu tổng hợp: ngưỡng mặt đường × khoảng cách gom cụm, grid và DBSCAN, seed 0–4, easy và hard. Báo cáo nêu cấu hình chọn trên seed 0–2 và số đo của nó trên seed 3–4 (và trên dữ liệu thật nếu có). |
| 40 | `report/individual/MSSV_HoTen.md` trả lời Q1–Q8, mỗi câu 5 điểm. Lấy số đo thực nghiệm từ `results.json` và `results/*.csv`. **Q7** ghi thêm phép tính tay cho yaw 2° ở 30 m và đối chiếu với `results/extrinsic.csv`. **Q8** nêu precision và recall trước/sau hợp nhất trong tầm nhìn camera từ `results/fusion.csv` và độ trễ p50/p95 từ `results.json`. Q5b thuộc Bonus C. |
| **100** | **Tổng phần bắt buộc** |
| +10 | Bonus (chọn một, tối đa +10): (A) chạy trên một chuỗi ONCE-style thật (VinFast theo NDA hoặc ONCE công khai) và so với dữ liệu tổng hợp, chỉ ghi số tổng hợp; (B) cài tiêu chí L-shape `"variance"` / `"area"` và so mean IoU với `"closeness"`; (C) cài `reliability_flag` (`lidarlab/reliability.py`), trả lời thêm Q5b trong báo cáo, chọn ngưỡng trên seed 0–2 và báo tỉ lệ cờ trên seed 3–4, gồm cả báo động giả trên dữ liệu sạch. Nộp `results/reliability.csv` để kiểm riêng Bonus C; (D) dùng `lidarlab/occupancy.py` dựng lưới chiếm dụng và so ô bị chiếm với nhãn. |

### Chọn cấu hình

- Chọn cấu hình bằng seed 0–2 (dev) và báo số đo cuối trên seed 3–4 (held-out). Nếu chọn theo F1, dùng kết quả held-out của `python run_all.py select`.
- Nếu dùng tiêu chí khác, ghi tiêu chí và cấu hình đã chọn ở Q6. Khi chấm, dùng `results/sweep.csv` sau khi checker xác minh kết quả. Lọc đúng mức `easy` hoặc `hard`, thuật toán gom cụm, `cluster_dist` và `ground_dist` của cấu hình đã báo. Lấy trung bình precision, recall và mean IoU của hai dòng seed 3 và 4 để đối chiếu với báo cáo. Tính F1 từ precision và recall trung bình.
- Với dữ liệu thật: nếu chọn tham số trên chính các khung hình đem báo cáo, phải ghi rõ điều đó trong báo cáo.
- Coach đối chiếu số đo và nội dung Q1–Q8 với kết quả. Checker kiểm tệp, số trong phần trả lời Q1–Q8 và các ô điền còn sót. Với Q7, checker kiểm riêng kết quả tính tay và số đo thực nghiệm. Nếu test và tệp kết quả đã qua kiểm tra, lệnh `--rerun` vẫn chạy lại các bước tất định khi báo cáo thiếu câu. Chấm lỗi báo cáo ở phần báo cáo. Khâu kiểm Bonus C tách khỏi bước chạy lại các kết quả bắt buộc. Độ trễ chỉ đối chiếu trong cùng lượt chạy vì phụ thuộc máy.

### So số đo để áp trần 60

Đổi precision, recall và mean IoU về thang 0–1 trước khi so. Nếu ghi phần trăm, chia cho 100. Làm tròn cả số báo cáo và số đối chiếu đến 4 chữ số thập phân. Nếu số nằm đúng giữa hai giá trị, làm tròn lên. Lấy độ lệch tuyệt đối của hai số đã làm tròn. Ví dụ, nếu số đối chiếu là 0,6751005 thì 0,6701 lệch đúng 0,0050, còn 0,6700 lệch 0,0051.

**Trần 60 điểm** áp dụng trong hai trường hợp dưới đây. Lỗi riêng của Bonus C tính ở mục bonus.

1. Có chỉ số precision, recall hoặc mean IoU lệch quá 0,0050 so với số đối chiếu của đúng cấu hình và tập đánh giá đã báo, hoặc đối chiếu lại kết quả bắt buộc bằng `verify.py --rerun` báo FAIL.
2. Cấu hình được chọn bằng số đo của seed 3–4 (hoặc bằng nhãn của chính các khung hình thật đem báo cáo) mà báo cáo không nói rõ.
