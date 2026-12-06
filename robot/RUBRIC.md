# Rubric Day 22 · Nhánh Robot (100 điểm)

**K5 L3L4 · Track 4 · Day 22 · Bài nộp cá nhân.** Chạy `python verify.py --rerun` trong thư mục `robot/` trước khi nộp.

| Hạng mục | Điểm | Cách chấm |
|---|---:|---|
| TODO 1–7 qua `tests/test_todos.py` | 30 | TODO 1–2 (camera) 8 điểm, TODO 3–4 (depth metrics) 10 điểm, TODO 5–7 (LiDAR) 12 điểm. Mỗi test TODO hỏng trừ phần điểm của TODO đó |
| `results.json` và `results/sweep.csv` qua `python verify.py --rerun` | 15 | Đủ mục, mọi số hữu hạn, chạy lại khớp trong sai lệch 1e-4. File sửa tay hoặc không khớp: 0 điểm mục này |
| Quét tham số và chọn thiết lập | 15 | Sweep đủ 60 dòng (8). Thiết lập chọn trên seed 0–4, số cuối báo trên seed 5–9, có lý do đánh đổi (7) |
| Báo cáo `report.md` | 40 | 5 câu × 8 điểm. Mỗi câu: dùng đúng số của bài (3), giải thích đúng cơ chế (3), kết luận rõ ràng (2) |
| **Tổng** | **100** | |
| Bonus | +10 | Một trong hai: (A) chấm mô hình HF relative và metric, giải thích khác biệt; (B) chạy KITTI hoặc VinFast ≥ 20 khung và so với khung tổng hợp. Tổng điểm không quá 100 |

**Trần 60 điểm** nếu số trong báo cáo không khớp với số chạy lại, hoặc nếu chọn thiết lập bằng seed giữ lại 5–9 (hoặc báo số trên seed 0–4 như kết quả cuối) mà không nói rõ.
