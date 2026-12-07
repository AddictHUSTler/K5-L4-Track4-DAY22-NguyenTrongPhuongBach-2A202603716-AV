# Chạy mã Day 22

Chọn một nhánh. Từ thư mục gốc, chạy `cd src/robot` hoặc `cd src/av`, rồi làm theo hướng dẫn cài đặt của nhánh.

| | Robot | AV |
| --- | --- | --- |
| Hướng dẫn cài đặt và chạy | [Robot](robot/README.md) | [AV](av/README.md) |
| Tệp chạy | `run_all.py` | `run_all.py` |
| Đầu vào | Cảnh mô phỏng và mẫu RGB-D TUM đi kèm | Cảnh LiDAR–camera tổng hợp |
| Đầu ra | `results.json` và các bảng CSV trong `results/` | `results.json` và các bảng CSV trong `results/` |
| Chỗ điền TODO | `perc3d/` | `lidarlab/` |

Trong thư mục nhánh, chạy `python run_all.py all` để sinh kết quả sau khi hoàn thành TODO. Điền báo cáo theo [hướng dẫn nộp](../SUBMISSION.md), rồi chạy `python verify.py --rerun` từ thư mục nhánh để tự kiểm.
