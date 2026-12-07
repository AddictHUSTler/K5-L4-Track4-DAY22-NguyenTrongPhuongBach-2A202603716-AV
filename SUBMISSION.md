# Nộp bài Day 22 · Track 4

Bài cá nhân. Chọn **Robot** hoặc **AV**. Nộp URL fork public tại **LMS, mục Day 22**, trước **23:59 ngày 08/12/2026, giờ Việt Nam (UTC+7)**.

## Tên repo

Fork repo Student do Key Coach gửi. Dùng mẫu `K5-<Level>-Track4-DAY22-HoVaTen-MSSV-<Nhãnh>`. Thay `<Level>` bằng `L3` hoặc `L4` theo lớp, chọn hậu tố `Robot` hoặc `AV`, viết họ tên không dấu và không khoảng trắng.

- Robot dùng tên như `K5-L3-Track4-DAY22-NguyenVanA-12345-Robot`.
- AV dùng tên như `K5-L4-Track4-DAY22-NguyenVanA-12345-AV`.

## Về thư mục gốc

Nếu terminal đang ở `src/robot/` hoặc `src/av/`, chạy `cd ../..` để quay về thư mục chứa `README.md` và `src/`. Chạy các lệnh nộp bên dưới từ thư mục đó.

## Báo cáo cá nhân

Từ thư mục gốc của repo, chép mẫu [Robot](report/individual/robot_template.md) hoặc [AV](report/individual/av_template.md) thành tệp mới `report/individual/MSSV_HoTen.md`, ví dụ `report/individual/12345_NguyenVanA.md`. Thay `MSSV_HoTen.md` trong các lệnh bên dưới bằng tên tệp thật. Checker tự tìm một báo cáo đã đặt tên đúng trong thư mục này. Giữ các tiêu đề đánh số của mẫu (sáu câu Robot hoặc tám câu AV) và thay các ô `<điền>` bằng câu trả lời và số đo.

## Robot

Nộp mã TODO 1–9 trong `src/robot/perc3d/`, `src/robot/results.json`, bốn tệp CSV kết quả và báo cáo sáu câu. Nếu làm bonus Depth Anything V2, thêm tệp kết quả tương ứng trong `src/robot/results/`. Ghi `threshold` và `eps` ở câu 6. Nếu dùng cấu hình LiDAR khác cả cấu hình mặc định lẫn cấu hình F1 cao nhất trên seed 0–4, thêm tệp bằng `git add -- src/robot/results/ground_choice.json`.

Từ thư mục gốc, dùng môi trường Python của [nhánh Robot](src/robot/README.md). Nếu chưa có kết quả cuối, chạy `python src/robot/run_all.py all` để lấy số đo. Điền báo cáo rồi kiểm tra và thêm tệp.

```bash
python src/robot/verify.py --rerun
git add -- src/robot/perc3d/ src/robot/results.json src/robot/results/sweep.csv src/robot/results/sparse_sweep.csv src/robot/results/stereo_sweep.csv src/robot/results/tum.csv report/individual/MSSV_HoTen.md
```

## AV

Nộp mã TODO 1–8 trong `src/av/lidarlab/`, `src/av/results.json`, ba tệp CSV kết quả và báo cáo Q1–Q8. Nếu làm Bonus C, từ thư mục gốc chạy `python src/av/run_all.py reliability` sau khi sinh kết quả bắt buộc. Trả lời thêm Q5b và chạy `git add -- src/av/results/reliability.csv`. Checker báo mục Bonus C riêng để Coach chấm phần bonus.

Từ thư mục gốc, dùng môi trường Python của [nhánh AV](src/av/README.md). Nếu chưa có kết quả cuối, chạy `python src/av/run_all.py all` để lấy số đo. Điền báo cáo rồi kiểm tra và thêm tệp. Lượt `--rerun` đo lại đủ 180 dòng sweep và có thể mất vài phút trên CPU.

```bash
python src/av/verify.py --rerun
git add -- src/av/lidarlab/ src/av/results.json src/av/results/sweep.csv src/av/results/extrinsic.csv src/av/results/fusion.csv report/individual/MSSV_HoTen.md
```

## Nộp bài chưa hoàn thành

Nếu chưa làm xong, vẫn gửi URL fork public qua LMS trước hạn. Trong báo cáo, ghi phần đã làm và phần còn thiếu. Coach chấm các phần có bằng chứng theo rubric.

Từ thư mục gốc, thêm từng tệp mã đã sửa, báo cáo và các tệp kết quả đã sinh. Lệnh sau dành cho bài Robot mới hoàn thành phần camera. Thay `MSSV_HoTen.md` bằng tên tệp thật.

```bash
git add -- src/robot/perc3d/camera.py report/individual/MSSV_HoTen.md
```

Với AV, chọn tệp đã làm trong `src/av/lidarlab/`. Khi đã thêm các tệp hiện có, làm tiếp bước push và gửi link bên dưới.

## Push và gửi link

Nếu đã làm đủ bài, xử lý các mục `[FAIL]` trước khi push. Nếu PowerShell chặn chạy script kích hoạt môi trường, thay `python` trong các lệnh tại thư mục gốc bằng `.\src\robot\.venv\Scripts\python.exe` hoặc `.\src\av\.venv\Scripts\python.exe`, tùy nhánh.

Kiểm tra `origin` trỏ về fork của bạn và danh sách tệp chỉ gồm phần cần nộp. Giữ dữ liệu VinFast, hình vẽ từ VinFast, `runs/` và `.venv/` ngoài bài nộp. Chỉ ghi số tổng hợp từ VinFast trong báo cáo.

```bash
git remote get-url origin
git diff --cached --name-only
git commit -m "Nop bai Day 22"
git push -u origin HEAD
```

Nếu Git yêu cầu thông tin tác giả, đặt `git config user.name "Ho Va Ten"` và `git config user.email "EMAIL_GITHUB"` trong repo này. Bạn có thể dùng địa chỉ `noreply` trong cài đặt GitHub.

Mở fork public, kiểm tra tệp trên GitHub rồi gửi URL qua LMS, mục Day 22.
