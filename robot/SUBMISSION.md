# Hướng dẫn nộp bài Day 22 · Nhánh Robot

**K5 L3L4 · Track 4 · Day 22 · Bài nộp cá nhân.**

## Tên repo

`K5-L3L4-Track4-DAY22-HoVaTen-MSSV-Robot`, ví dụ `K5-L3L4-Track4-DAY22-NguyenVanA-12345-Robot`.

## File nộp

Các đường dẫn tính từ thư mục `robot/`.

| File | Nội dung |
|---|---|
| `perc3d/camera.py`, `perc3d/metrics.py`, `perc3d/stereo.py`, `perc3d/lidar.py` | TODO 1–9 |
| `results.json` | output của `python run_all.py all` |
| `results/sweep.csv` | 60 dòng quét tham số |
| `report.md` | trả lời 6 câu hỏi, theo `report_template.md` |
| `results/depth_hf*.json` hoặc `results/ground_choice.json` | tùy chọn (bonus hoặc thiết lập tự chọn) |

**Không commit file VinFast hay ảnh/biểu đồ vẽ từ khung VinFast.** Số tổng hợp trong báo cáo thì được. Kết quả dữ liệu thật nằm trong `runs/` và đã bị `.gitignore` chặn.

## Kiểm tra trước khi nộp

Trong thư mục `robot/`:

```bash
python run_all.py all
python verify.py --rerun
```

Mọi mục phải `[PASS]`.

## Đẩy repo và gửi link

Tạo repo trống trên GitHub với tên ở trên, rồi chạy từ thư mục gốc của repo đã clone:

```bash
git remote rename origin upstream
git remote add origin https://github.com/<tai-khoan>/K5-L3L4-Track4-DAY22-HoVaTen-MSSV-Robot.git
git add -- robot/perc3d robot/results.json robot/results/sweep.csv robot/report.md
git commit -m "Day 22 robot: perception lab"
git push -u origin main
```

Nếu có file bonus, thêm chúng vào `git add --`. Chạy `git status` trước khi commit để chắc không có file VinFast, `runs/` hay `.venv/`.

Gửi link repo qua kênh nhận bài Day 22 do Key Coach thông báo, trước **23:59 (UTC+7)** ngày lab.
