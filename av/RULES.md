# Quy tắc Day 22 · K5 L3L4 · Track 4 · Nhánh AV

## Bài cá nhân và kết quả thực nghiệm

- Mỗi học viên nộp repo cá nhân theo [hướng dẫn nộp](SUBMISSION.md), gồm mã làm TODO, `results.json` và `results/sweep.csv` do mã nộp sinh ra, và `report.md` dùng số đo của chính bài.
- Chạy lệnh từ bên trong `av/`. Giữ nguyên cấu trúc thư mục, script và test của lab để Coach chạy lại.
- Không sửa hay xoá test để làm cho test qua. Không sửa `PIPELINE_DEFAULTS`, danh sách seed hay lưới sweep trong `run_all.py` cho phần bắt buộc. Muốn thử thêm thì dùng tham số dòng lệnh và ghi vào báo cáo.
- Chọn cấu hình trên seed 0–2, báo cáo trên seed 3–4, theo [rubric](RUBRIC.md).
- Mọi lựa chọn ngẫu nhiên trong lab dùng seed cố định. Nếu bạn thêm thí nghiệm có yếu tố ngẫu nhiên, ghi seed đã dùng.

## Dùng AI và trao đổi bài

Làm theo thông báo của Key Coach cho Day 22 về phạm vi dùng AI, cách ghi nhận hỗ trợ và mức độ trao đổi bài được phép. Mỗi học viên chịu trách nhiệm về mã, kết quả và nội dung giải thích trong repo của mình.

## Nộp bài và hạn nộp

- Gửi link repo qua kênh Day 22 do Key Coach thông báo. Mẫu tên và các file cần có nằm trong [SUBMISSION.md](SUBMISSION.md).
- Hạn mặc định là **23:59 ngày làm lab (08/12/2026), giờ Việt Nam (UTC+7)**. Dùng mốc riêng nếu Key Coach đã thông báo. Mức trừ khi nộp muộn theo quy định của lớp.

## Bảo mật và dữ liệu

- Bộ LiDAR/camera VinFast thuộc NDA, chỉ dùng cho học thuật. **Không commit file VinFast nào** (điểm `.bin`, ảnh, nhãn, `calib.json`) và **không commit ảnh hay biểu đồ vẽ từ khung hình VinFast**. Số tổng hợp (P, R, mean IoU, số FN/FP, thời gian) trong báo cáo thì được phép.
- Chỉ đọc dữ liệu thật từ đường dẫn truyền vào dòng lệnh (`--seq`, `--labels`) hoặc biến môi trường `VF_ROOT` / `VF_LABELS`. Không chép dữ liệu vào trong repo.
- `.gitignore` đã loại `data/`, `runs/`, `*.bin`, `*.pcd`, `*.npz`, `*.npy`, `*.jpg`, `*.png` (trừ trong `guide/`). Đừng gỡ các dòng này.
- Giữ khoá API, token và thông tin đăng nhập ngoài repo.
