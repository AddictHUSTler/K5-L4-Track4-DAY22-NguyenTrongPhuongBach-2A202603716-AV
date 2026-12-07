# Rubric Day 22 · Nhánh Robot (100 điểm)

**K5 L3L4 · Track 4 · Day 22 · Bài nộp cá nhân.** Chạy `python verify.py --rerun` trong thư mục `robot/` trước khi nộp.

| Hạng mục | Điểm | Cách chấm |
|---|---:|---|
| TODO 1–9 qua `tests/test_todos.py` | 30 | TODO 1–2 (camera) 7 điểm, TODO 3–4 và 8 (depth metrics, sai số XYZ) 10 điểm, TODO 9 (stereo) 3 điểm, TODO 5–7 (LiDAR) 10 điểm. Mỗi test TODO hỏng trừ phần điểm của TODO đó |
| `results.json` và `results/*.csv` (sweep, sparse_sweep, stereo_sweep, tum) qua `python verify.py --rerun` | 15 | Đủ mục, mọi số hữu hạn, chạy lại khớp trong sai lệch 1e-4. File sửa tay hoặc không khớp: 0 điểm mục này |
| Quét tham số và chọn thiết lập | 15 | Sweep đủ 60 dòng (6). Thiết lập LiDAR chọn trên seed 0–4, số cuối báo trên seed 5–9, có lý do đánh đổi (6). Nêu mật độ điểm thưa tối thiểu chấp nhận được và cấu hình SGBM, đều có lý do (3) |
| Báo cáo `report.md` | 40 | Câu 1–4 × 7 điểm, câu 5–6 × 6 điểm. Mỗi câu: dùng đúng số của bài, giải thích đúng cơ chế, kết luận rõ ràng |
| **Tổng** | **100** | |
| Bonus | +10 | Một trong hai: (A) chấm mô hình HF relative và metric, chạy `tum --predictor hf`, giải thích khác biệt; (B) chạy KITTI hoặc VinFast ≥ 20 khung và so với khung tổng hợp. Tổng điểm không quá 100 |

**Trần 60 điểm** nếu số trong báo cáo không khớp với số chạy lại, hoặc nếu chọn thiết lập bằng seed giữ lại 5–9 (hoặc báo số trên seed 0–4 như kết quả cuối) mà không nói rõ.
