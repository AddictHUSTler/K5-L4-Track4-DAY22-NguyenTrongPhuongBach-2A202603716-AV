# Nộp bài Day 22 · Track 4 · Nhánh Robot

## Tên repo

Đặt tên lúc fork [repo Student](../README.md#bước-0--fork-và-clone). Thay `<Level>` bằng `L3` hoặc `L4`, viết họ tên không dấu, không khoảng trắng và điền mã số học viên vào `MSSV`.

Mẫu `K5-<Level>-Track4-DAY22-HoVaTen-MSSV-Robot`. Ví dụ `K5-L3-Track4-DAY22-NguyenVanA-12345-Robot`.

## File nộp

| File | Nội dung |
|---|---|
| `robot/perc3d/` | Mã TODO 1–9 |
| `robot/results.json` | Kết quả chính |
| `robot/results/sweep.csv`, `robot/results/sparse_sweep.csv`, `robot/results/stereo_sweep.csv`, `robot/results/tum.csv` | Các bảng do `python run_all.py all` tạo |
| `robot/report.md` | Sáu câu trả lời theo [mẫu báo cáo](report_template.md) |

Nếu làm bonus dùng Depth Anything V2 hoặc lưu cấu hình tự chọn, nộp thêm file kết quả tương ứng trong `robot/results/`. Với VinFast chỉ ghi số tổng hợp trong báo cáo. Giữ dữ liệu, hình minh họa từ VinFast, `runs/` và `.venv/` ngoài bài nộp.

## Kiểm tra và nộp

Trong thư mục `robot/`, chạy `all` để lấy số đo rồi điền đủ 6 câu trong `report.md`.

```bash
python run_all.py all
```

Sau khi điền báo cáo, chạy lệnh dưới đây và sửa các mục `[FAIL]`.

```bash
python verify.py --rerun
```

Về thư mục gốc của fork, kiểm tra `origin` trỏ về fork của bạn rồi commit và push.

```bash
git remote get-url origin
git add -- robot/perc3d/ robot/results.json robot/results/sweep.csv robot/results/sparse_sweep.csv robot/results/stereo_sweep.csv robot/results/tum.csv robot/report.md
git diff --cached --name-only
git commit -m "Nop bai Day 22 Robot"
git push -u origin HEAD
```

Nếu Git yêu cầu thông tin tác giả, dùng `git config user.name "Ho Va Ten"` và `git config user.email "EMAIL_GITHUB"` trong repo này. Bạn có thể dùng địa chỉ `noreply` trong cài đặt GitHub.

Mở fork **public** để kiểm tra các tệp đã lên GitHub. Gửi URL fork qua **LMS, mục Day 22**, trước **23:59 ngày 08/12/2026, giờ Việt Nam (UTC+7)**.
