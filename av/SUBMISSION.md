# Nộp bài Day 22 · Track 4 · Nhánh AV

## Tên repo

Đặt tên lúc fork [repo Student](../README.md#bước-0--fork-và-clone). Thay `<Level>` bằng `L3` hoặc `L4`, viết họ tên không dấu, không khoảng trắng và điền mã số học viên vào `MSSV`.

Mẫu `K5-<Level>-Track4-DAY22-HoVaTen-MSSV-AV`. Ví dụ `K5-L4-Track4-DAY22-NguyenVanA-12345-AV`.

## File nộp

| File | Nội dung |
|---|---|
| `av/lidarlab/` | Mã TODO 1–8 và mã bonus nếu có |
| `av/results.json` | Kết quả chính |
| `av/results/sweep.csv`, `av/results/extrinsic.csv`, `av/results/fusion.csv` | Các bảng do `python run_all.py all` tạo |
| `av/report.md` | Q1–Q8 theo [mẫu báo cáo](report_template.md) |
| `av/results/reliability.csv` | Chỉ thêm nếu làm Bonus C. Trả lời thêm Q5b trong báo cáo. |

Với VinFast chỉ ghi số tổng hợp trong báo cáo. Giữ dữ liệu, hình minh họa từ VinFast, `runs/` và `.venv/` ngoài bài nộp.

## Kiểm tra và nộp

Trong thư mục `av/`, chạy `all` để lấy số đo rồi điền Q1–Q8 trong `report.md`. Dùng `python verify.py` để kiểm nhanh hoặc `--rerun` để đo lại đủ 180 dòng sweep và các bước tất định. Cả `all` và lượt kiểm đầy đủ có thể mất vài phút trên CPU.

```bash
python run_all.py all
```

Sau khi điền báo cáo, chạy lệnh dưới đây và sửa các mục `[FAIL]`.

```bash
python verify.py --rerun
```

Về thư mục gốc của fork, kiểm tra `origin` trỏ về fork của bạn rồi thêm các tệp cần nộp.

```bash
git remote get-url origin
git add -- av/lidarlab/ av/results.json av/results/sweep.csv av/results/extrinsic.csv av/results/fusion.csv av/report.md
```

Nếu làm Bonus C, chạy thêm `git add -- av/results/reliability.csv`. Sau đó kiểm danh sách tệp, commit và push.

```bash
git diff --cached --name-only
git commit -m "Nop bai Day 22 AV"
git push -u origin HEAD
```

Nếu Git yêu cầu thông tin tác giả, dùng `git config user.name "Ho Va Ten"` và `git config user.email "EMAIL_GITHUB"` trong repo này. Bạn có thể dùng địa chỉ `noreply` trong cài đặt GitHub.

Mở fork **public** để kiểm tra các tệp đã lên GitHub. Gửi URL fork qua **LMS, mục Day 22**, trước **23:59 ngày 08/12/2026, giờ Việt Nam (UTC+7)**.
