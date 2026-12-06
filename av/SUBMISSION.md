# Nộp bài Day 22 · K5 L3L4 · Track 4 · Nhánh AV

Nộp repo GitHub cá nhân. Giữ cấu trúc lab để Coach chạy lại test và thí nghiệm.

## Tên repo

Dùng mẫu `K5-L3L4-Track4-DAY22-HoVaTen-MSSV-AV`. Viết họ tên không dấu, không khoảng trắng, điền mã số học viên vào `MSSV`.

## File nộp

| File | Nội dung |
|---|---|
| `av/lidarlab/` | Mã làm TODO 1–7. Giữ các file và test khác của lab. |
| `av/results.json` | Đầu ra của `python run_all.py all` (thêm `pipeline_*` nếu bạn chạy thêm, ví dụ Patchwork++). |
| `av/results/sweep.csv` | Đầu ra sweep của `run_all.py all`. |
| `av/report.md` | Báo cáo theo `report_template.md`, trả lời sáu câu hỏi trong README. |
| Mã bonus (nếu có) | Ví dụ tiêu chí L-shape mới trong `lidarlab/perception.py`. Bonus dữ liệu thật: chỉ ghi số tổng hợp vào `report.md`. |

**Không commit:** dữ liệu VinFast hay bất kỳ file, điểm, nhãn, ảnh nào lấy từ đó; ảnh hoặc biểu đồ vẽ từ khung hình VinFast; thư mục `runs/`, `data/`, `.venv/`. Số tổng hợp trong báo cáo thì được phép.

Kiểm tra trước khi nộp, từ bên trong `av/`:

```bash
python run_all.py all
python verify.py --rerun
```

`verify.py` in một dòng `[PASS]`/`[FAIL]` cho mỗi mục và dòng cuối `N/M mục PASS`. Sửa hết các mục FAIL trước khi nộp.

## Đẩy repo và gửi link

1. Tạo repo GitHub trống tên như trên. Nếu `origin` đang trỏ về repo đề:

   ```bash
   git remote rename origin upstream
   git remote add origin https://github.com/TaiKhoan/TenRepo.git
   ```

2. Thêm mã, kết quả và báo cáo, kiểm tra danh sách file rồi commit:

   ```bash
   git add -- av/lidarlab/ av/results.json av/results/sweep.csv av/report.md
   git diff --cached --name-only      # không được có .bin, .jpg, .png ngoài guide/, runs/, data/
   git commit -m "Nộp bài Day 22 AV"
   git push -u origin HEAD
   ```

3. Mở repo trên GitHub để kiểm tra rồi gửi URL vào kênh nhận bài Day 22. Nếu repo riêng tư, cấp quyền xem theo hướng dẫn của lớp.

Hạn mặc định: **23:59 ngày 08/12/2026, giờ Việt Nam (UTC+7)**, trừ khi Key Coach thông báo mốc khác.
