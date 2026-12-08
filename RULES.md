# Quy tắc chung Day 22 · K5 L3L4 · Track 4

Áp dụng cho cả hai nhánh. Mỗi nhánh có thêm quy tắc riêng trong `src/robot/RULES.md` hoặc `src/av/RULES.md`.

## Bài cá nhân

- Mỗi học viên nộp một fork public cho **một** nhánh. Code TODO, kết quả và báo cáo là của bạn.
- Lấy số đo thực nghiệm từ tệp kết quả do mã nộp sinh ra. Giữ nguyên các tệp đó.
- Q7 của AV yêu cầu thêm phép tính tay. Ghi cách tính rồi đối chiếu với số đo thực nghiệm.
- Không sửa hay xoá test, không sửa `verify.py`, không đổi seed hay lưới quét bắt buộc trong `run_all.py`.

## Dùng AI và trao đổi

Làm theo thông báo của Key Coach cho Day 22 về phạm vi dùng AI và mức trao đổi được phép. Ghi ngắn trong báo cáo bạn đã dùng AI vào việc gì. Bạn phải giải thích được mọi dòng code đã nộp.

## Hạn nộp

Nộp URL fork qua **LMS, mục Day 22**, trước **23:59 ngày 08/12/2026, giờ Việt Nam (UTC+7)**. Nộp muộn theo quy định của lớp.

## Dữ liệu và bảo mật

- **Bộ dữ liệu VinFast có điều khoản bảo mật, chỉ dùng cho học thuật trong chương trình.** Học viên được cấp đã cam kết không phát tán. Không commit, upload hay gửi file VinFast (điểm `.bin`, nhãn, ảnh, calib), và không commit ảnh hay biểu đồ vẽ từ khung VinFast. Số tổng hợp (precision, recall, mean IoU, số box...) trong báo cáo thì được.
- Code chỉ đọc VinFast từ đường dẫn truyền qua dòng lệnh hoặc biến môi trường `VF_ROOT` / `VF_LABELS`. Không chép dữ liệu vào repo.
- KITTI và ONCE có giấy phép riêng. Không commit dữ liệu của các bộ này.
- `.gitignore` đã chặn `data/`, `runs/`, `*.bin`, `*.pcd`, `*.npz`, `*.npy`, ảnh ngoài `docs/`, `.venv/`. Không xoá các dòng đó.
- Không commit token, mật khẩu hay khoá API (kể cả token Hugging Face).
