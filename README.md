# Day 22 · Nhận thức 3D · K5 L3L4 · Track 4

**Day 22 (08/12/2026) · Bài nộp cá nhân.** Bạn chọn **một** trong hai nhánh dưới đây và làm hết nhánh đó. Hai nhánh cùng mục tiêu: tự viết các bước chính của nhận thức 3D, quét tham số, chọn thiết lập trên tập tuning và báo số trên tập giữ lại. Cả hai chạy offline trên CPU laptop, **không cần tải dữ liệu**.

| | Nhánh Robot | Nhánh xe tự hành (AV) |
|---|---|---|
| Thư mục | [`robot/`](robot/README.md) | [`av/`](av/README.md) |
| Nội dung | Depth từ camera đầu robot (cảnh MuJoCo trong nhà) + LiDAR: back-project, chiếu z-buffer, metric depth, căn scale/shift, RANSAC mặt đất, DBSCAN, chấm box | Pipeline LiDAR cổ điển trên chuỗi ONCE tổng hợp: đổi trục, RANSAC mặt đường, gom cụm grid/DBSCAN, hộp L-shape, IoU hộp xoay, ghép Hungarian, lỗi cảm biến |
| Số TODO | 7 | 7 (9 khối code) |
| Nguồn mã | Repo mô phỏng robot `track4-sim-resources` của Track 4 | AI20K-AV-SIM (tác giả: anh Mậu Dũng), MIT licence, xem [`av/NOTICE`](av/NOTICE) |
| Bonus (+10) | Mô hình Depth Anything V2 (relative / metric), hoặc KITTI / VinFast | Chuỗi ONCE-style thật, hoặc tiêu chí L-shape khác |
| Tên repo nộp | `K5-L3L4-Track4-DAY22-HoVaTen-MSSV-Robot` | `K5-L3L4-Track4-DAY22-HoVaTen-MSSV-AV` |

Gợi ý chọn: thích camera, depth, robot trong nhà → **Robot**. Thích LiDAR xe, box xoay, đánh giá detection → **AV**. Không nhánh nào dễ hơn hẳn; rubric mỗi nhánh đều 100 điểm.

> Đây là tài liệu hỗ trợ học tập của Track 4: các con số và ngưỡng là khuyến nghị cho buổi lab, không phải yêu cầu đánh giá chính thức của chương trình.

## Bắt đầu

```bash
git clone <link repo đề do Key Coach gửi>
cd K5-L3L4-Track4-Day22-3D-Perception
cd robot      # hoặc: cd av
```

Sau đó làm theo README của nhánh. **Mọi lệnh chạy từ bên trong thư mục nhánh**, venv cũng tạo trong thư mục đó. Hướng dẫn trực quan: [guide/index.html](guide/index.html).

Tài liệu từng nhánh:

| | Robot | AV |
|---|---|---|
| Hướng dẫn | [README](robot/README.md) | [README](av/README.md) |
| Checkpoint 3 giờ | [CHECKPOINTS](robot/CHECKPOINTS.md) | [CHECKPOINTS](av/CHECKPOINTS.md) |
| Rubric (100) | [RUBRIC](robot/RUBRIC.md) | [RUBRIC](av/RUBRIC.md) |
| Nộp bài | [SUBMISSION](robot/SUBMISSION.md) | [SUBMISSION](av/SUBMISSION.md) |
| Quy tắc riêng | [RULES](robot/RULES.md) | [RULES](av/RULES.md) |

Quy tắc chung cho cả hai nhánh: [RULES.md](RULES.md).

## Nộp bài

Chỉ nộp **một** nhánh. Trong nhánh đã chọn, chạy `python verify.py --rerun` rồi làm theo SUBMISSION của nhánh đó. Hạn mặc định **23:59 ngày 08/12/2026 (UTC+7)**, trừ khi Key Coach thông báo mốc khác.

## Góp ý bài lab (30 giây)

- **L3** mở form, chọn **Track 4** và **L3 · Day22**. [Form góp ý K5](https://docs.google.com/forms/d/e/1FAIpQLSd8Mh7YkGEn-hnaePgbli4KqJ8-rkzCrFOIjr3YyCcrDs1UHA/viewform)
- **L4** gửi góp ý qua kênh lớp và ghi **L4 · Day22 · Track 4 · 3D Perception**.
