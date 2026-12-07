# Quy tắc làm bài Day 22 · Nhánh Robot

**K5 L3L4 · Track 4 · Day 22 · Bài nộp cá nhân.**

## Bài cá nhân và kết quả thực nghiệm

- Mỗi học viên nộp một repo riêng. Code TODO và báo cáo phải do bạn viết.
- Mọi số trong báo cáo phải lấy từ `results.json`, `results/sweep.csv` hoặc file kết quả bonus do chính bạn chạy. Không sửa tay file kết quả.
- Không sửa hoặc xóa test trong `tests/`, không sửa `verify.py`, không đổi seed hay lưới quét trong `run_all.py`.
- Chọn thiết lập trên seed tuning 0–4, báo số cuối trên seed giữ lại 5–9. Nếu làm khác, ghi rõ trong báo cáo.

## Dùng AI và trao đổi bài

- Được dùng AI để hỏi khái niệm, đọc lỗi, gợi ý cách debug. Ghi ngắn trong báo cáo bạn đã dùng AI vào việc gì.
- Không dán nguyên code TODO do AI hoặc bạn khác viết mà không hiểu. Giảng viên có thể hỏi bạn giải thích bất kỳ dòng nào.
- Được thảo luận ý tưởng với bạn cùng lớp. Không chép code hay báo cáo của nhau.

## Nộp bài, nộp muộn và sửa sau hạn

- Nộp URL fork public qua **LMS, mục Day 22**, trước **23:59 ngày 08/12/2026, giờ Việt Nam (UTC+7)**. Xem [hướng dẫn nộp](SUBMISSION.md) để kiểm tên repo và danh sách tệp.
- Giữ fork public đến khi có điểm. Nộp muộn theo quy định của lớp.

## Bảo mật và dữ liệu

- **Bộ dữ liệu VinFast có điều khoản bảo mật, chỉ dùng cho mục đích học thuật.** Không commit file VinFast (điểm `.bin`, nhãn, ảnh) và không commit ảnh hay biểu đồ vẽ từ khung VinFast. Số tổng hợp (precision, recall, số box mỗi khung...) trong báo cáo thì được.
- Code chỉ đọc VinFast từ đường dẫn truyền qua tham số dòng lệnh hoặc biến môi trường `VF_ROOT` / `VF_LABELS`. Không chép dữ liệu vào repo.
- KITTI có giấy phép riêng. Không commit dữ liệu KITTI.
- `.gitignore` đã chặn `data/`, `runs/`, `*.bin`, `*.npz`, ảnh ngoài `guide/`, `.venv/`. Không xóa các dòng đó.
- Không commit token, mật khẩu hay khóa API (kể cả token Hugging Face).
