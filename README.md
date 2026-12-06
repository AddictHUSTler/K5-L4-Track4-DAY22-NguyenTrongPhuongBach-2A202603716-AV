<p align="center">
  <img src="guide/assets/hero.svg" alt="Nhận thức 3D từ pixel đến box · Track 4 · Day 22" width="100%">
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-2e548a?style=flat-square">
  <img alt="Buổi" src="https://img.shields.io/badge/bu%E1%BB%95i-3%20gi%E1%BB%9D-1a3355?style=flat-square">
  <img alt="Phần cứng" src="https://img.shields.io/badge/CPU-offline%2C%20kh%C3%B4ng%20t%E1%BA%A3i%20d%E1%BB%AF%20li%E1%BB%87u-2f8f5b?style=flat-square">
  <img alt="Track" src="https://img.shields.io/badge/AI20K-Track%204%20%C2%B7%20Day%2022-667085?style=flat-square">
</p>

<h3 align="center">Robot và xe tự hành nhìn thế giới 3D thế nào,<br><em>và ta đo nó đúng đến đâu?</em></h3>

---

**Day 22 (08/12/2026) · Bài nộp cá nhân.** Bạn chọn **một** trong hai nhánh và làm hết nhánh đó. Hai nhánh cùng mục tiêu: tự viết các bước chính của nhận thức 3D, quét tham số, chọn thiết lập trên tập tuning và báo số trên tập giữ lại. Cả hai chạy offline trên CPU laptop, **không cần tải dữ liệu**.

| Nhánh Robot · camera đầu robot trong MuJoCo | Nhánh AV · LiDAR xe trong AI20K-AV-SIM |
|---|---|
| <img src="guide/assets/sim-g1.png" alt="Robot Unitree G1 trong phòng MuJoCo" width="420"> | <img src="guide/assets/avsim-data.png" alt="Chuỗi LiDAR tổng hợp có nhãn trong trình xem AV-SIM" width="420"> |
| <img src="guide/assets/robot-depth.png" alt="Ảnh camera, depth thật, depth dự đoán và đám mây điểm" width="420"> | <img src="guide/assets/av-bev.png" alt="Box L-shape nhìn từ trên xuống, không lỗi và mất 75% điểm" width="420"> |
| Ảnh → depth → đám mây điểm 3D. Depth Anything V2 Small, căn trong không gian disparity: AbsRel 0,061 | Cùng một khung: không lỗi bắt 9/9 xe, mất 75% điểm LiDAR thì còn 0/8 |

Ảnh chụp từ hai công cụ mô phỏng của Track 4: trình xem robot `track4-sim-resources` và AI20K-AV-SIM (tác giả: anh Mậu Dũng). Hai hàng trên là dữ liệu tổng hợp, bạn dùng đúng loại này trong lab.

### Dữ liệu VinFast thật (bảo mật)

| Chiếu điểm LiDAR lên camera trước (cam01) | Cùng pipeline trên hai chuỗi VinFast |
|---|---|
| <img src="guide/assets/vf-camera.png" alt="Ảnh camera VinFast có điểm LiDAR tô màu theo độ sâu và hộp 3D dự đoán" width="420"> | <img src="guide/assets/vf-bev.png" alt="Nhìn từ trên xuống hai chuỗi VinFast: mặt đường xám, điểm vật thể xanh, hộp đỏ" width="420"> |
| Điểm LiDAR tô theo độ sâu, hộp trắng là hộp L-shape chiếu ngược lên ảnh (TODO 7) | Chuỗi 01: 121 hộp, phần lớn là cột, tường, cây. Chuỗi 03: mặt đường dốc, RANSAC một mặt phẳng xếp nhầm cả điểm của xe gần vào mặt đường (vệt xám hình chữ nhật) |

Dữ liệu chưa có nhãn nên ảnh chỉ có hộp dự đoán. Ảnh thuộc thoả thuận bảo mật của chương trình: chỉ dùng trong lab, không chia sẻ ra ngoài.

## Chọn nhánh

| | Nhánh Robot | Nhánh xe tự hành (AV) |
|---|---|---|
| Thư mục | [`robot/`](robot/README.md) | [`av/`](av/README.md) |
| Nội dung | Depth từ camera đầu robot (cảnh MuJoCo trong nhà) + LiDAR: back-project, chiếu z-buffer, metric depth, căn scale/shift, RANSAC mặt đất, DBSCAN, chấm box | Pipeline LiDAR cổ điển trên chuỗi ONCE tổng hợp: đổi trục, RANSAC mặt đường, gom cụm grid/DBSCAN, hộp L-shape, IoU hộp xoay, ghép Hungarian, lỗi cảm biến |
| Số TODO | 7 | 7 (9 khối code) |
| Nguồn mã | Repo mô phỏng robot `track4-sim-resources` của Track 4 | AI20K-AV-SIM (tác giả: anh Mậu Dũng), MIT licence, xem [`av/NOTICE`](av/NOTICE) |
| Bonus (+10) | Mô hình Depth Anything V2 (relative / metric), hoặc KITTI / VinFast | Chuỗi ONCE-style thật, hoặc tiêu chí L-shape khác |
| Tên repo nộp | `K5-L3L4-Track4-DAY22-HoVaTen-MSSV-Robot` | `K5-L3L4-Track4-DAY22-HoVaTen-MSSV-AV` |

Gợi ý chọn: thích camera, depth, robot trong nhà → **Robot**. Thích LiDAR xe, box xoay, đánh giá detection → **AV**. Không nhánh nào dễ hơn hẳn. Rubric mỗi nhánh đều 100 điểm: 30 code TODO · 15 file kết quả · 15 quét và chọn thiết lập · 40 báo cáo, cộng bonus +10.

> Đây là tài liệu hỗ trợ học tập của Track 4: các con số và ngưỡng là khuyến nghị cho buổi lab, không phải yêu cầu đánh giá chính thức của chương trình.

## Bắt đầu

```bash
git clone <link repo đề do Key Coach gửi>
cd K5-L3L4-Track4-Day22-3D-Perception
cd robot      # hoặc: cd av
```

Sau đó làm theo README của nhánh. **Mọi lệnh chạy từ bên trong thư mục nhánh**, venv cũng tạo trong thư mục đó. Hướng dẫn trực quan (mở bằng trình duyệt, chạy cả khi offline): [guide/index.html](guide/index.html).

## Lịch buổi học (3 giờ)

**Nhánh Robot**

```mermaid
flowchart LR
    S["0:00 Cài đặt<br/>5 test có sẵn PASS"] --> C["0:10 Camera<br/>TODO 1–2"]
    C --> D["0:40 Chấm depth<br/>TODO 3–4"]
    D --> L["1:15 LiDAR<br/>TODO 5–7"]
    L --> W["2:00 Quét tham số<br/>chọn seed 0–4, báo 5–9"]
    W --> R["2:30 Báo cáo<br/>verify.py --rerun"]
```

**Nhánh AV**

```mermaid
flowchart LR
    S["0:00 Cài đặt<br/>13 test có sẵn PASS"] --> G["0:10 Trục + mặt đường<br/>TODO 1–2"]
    G --> B["0:50 Cụm, hộp, IoU<br/>TODO 3–6"]
    B --> A["1:40 TODO 7<br/>run_all all + select"]
    A --> R["2:20 Báo cáo<br/>verify.py --rerun"]
```

Chi tiết từng chặng và điểm tự kiểm: [robot/CHECKPOINTS.md](robot/CHECKPOINTS.md) · [av/CHECKPOINTS.md](av/CHECKPOINTS.md).

## Tài liệu từng nhánh

| | Robot | AV |
|---|---|---|
| Hướng dẫn | [README](robot/README.md) | [README](av/README.md) |
| Checkpoint 3 giờ | [CHECKPOINTS](robot/CHECKPOINTS.md) | [CHECKPOINTS](av/CHECKPOINTS.md) |
| Rubric (100) | [RUBRIC](robot/RUBRIC.md) | [RUBRIC](av/RUBRIC.md) |
| Nộp bài | [SUBMISSION](robot/SUBMISSION.md) | [SUBMISSION](av/SUBMISSION.md) |
| Quy tắc riêng | [RULES](robot/RULES.md) | [RULES](av/RULES.md) |

## Luật chơi

Bản đầy đủ: [quy tắc chung](RULES.md) và quy tắc riêng của nhánh.

> [!IMPORTANT]
> - **Chọn trên tập tuning, báo trên tập giữ lại.** Robot: chọn trên seed 0–4, báo seed 5–9. AV: chọn trên seed 0–2, báo seed 3–4. Chọn bằng chính tập báo cáo thì số đo lạc quan hơn thực tế.
> - **Mọi số trong báo cáo lấy từ file kết quả do code nộp sinh ra.** Không sửa tay file kết quả, không sửa hay xoá test, không sửa `verify.py`, không đổi seed hay lưới quét bắt buộc.
> - **Ảnh VinFast trong README do chương trình cung cấp theo thoả thuận bảo mật bạn đã ký:** chỉ xem trong chương trình, không chụp lại hay chia sẻ ra ngoài. Bài nộp của bạn không được thêm file, ảnh, điểm hay nhãn VinFast, kể cả ảnh tự vẽ từ khung VinFast. Bộ VinFast có điều khoản bảo mật, chỉ dùng cho học thuật trong chương trình. Báo cáo chỉ ghi số tổng hợp (precision, recall, mean IoU…).
> - **Đọc dữ liệu thật từ đường dẫn ngoài repo** (`VF_ROOT`, `VF_LABELS`, `--kitti-root`). Không chép KITTI, ONCE hay VinFast vào repo, không xoá các dòng chặn trong `.gitignore`.
> - Không commit token, mật khẩu hay khoá API (kể cả token Hugging Face).

## Nộp bài

Chỉ nộp **một** nhánh. Trong nhánh đã chọn, chạy `python verify.py --rerun` rồi làm theo SUBMISSION của nhánh đó. Hạn mặc định **23:59 ngày 08/12/2026 (UTC+7)**, trừ khi Key Coach thông báo mốc khác.

## Bản đồ repo

```text
README.md             trang này
RULES.md              quy tắc chung cho cả hai nhánh
guide/index.html      hướng dẫn trực quan chung;  guide/assets/  ảnh sim và biểu đồ đo
robot/                nhánh Robot
  perc3d/             camera.py (TODO 1–2) · metrics.py (TODO 3–4) · lidar.py (TODO 5–7) · data.py · predict.py
  run_all.py          depth · ground · sweep · all
  tests/test_todos.py chạy bằng: python tests/test_todos.py
  verify.py           kiểm bài trước khi nộp;  report_template.md  mẫu báo cáo 5 câu
av/                   nhánh xe tự hành
  lidarlab/           once.py · ground.py · perception.py · project.py (TODO 1–7) · faults.py · data.py
  run_all.py          pipeline · all · select · faults · viewer
  viewer/             realdata.html: xem chuỗi LiDAR trên trình duyệt (lấy từ AI20K-AV-SIM)
  tests/              test_reference.py (13 test có sẵn) · test_todos.py
  verify.py           kiểm bài trước khi nộp;  report_template.md  mẫu báo cáo 6 câu
```

<details>
<summary><b>Lỗi thường gặp</b></summary>

| Triệu chứng | Nguyên nhân | Cách gỡ |
|---|---|---|
| `No such file or directory: requirements.txt` | chạy ở thư mục gốc | `cd robot` hoặc `cd av` trước |
| PowerShell chặn `Activate.ps1` | chính sách chạy script của Windows | dùng thẳng `.\.venv\Scripts\python.exe` thay cho `python` |
| Test TODO báo `NotImplementedError` | chưa làm TODO đó | bình thường trên starter, làm xong TODO thì test chuyển PASS |
| `ModuleNotFoundError: perc3d` / `lidarlab` | chạy script từ sai thư mục | mọi lệnh chạy từ trong `robot/` hoặc `av/` |
| `pytest: command not found` (nhánh AV) | chưa kích hoạt venv | `python -m pytest -q` sau khi kích hoạt `.venv` |
| `verify.py` báo kết quả không khớp | sửa code nhưng chưa chạy lại | `python verify.py --rerun` |
| Bonus `--predictor hf` báo thiếu `torch` | chưa cài gói bonus | `python -m pip install torch transformers` (vài trăm MB) |
| `--ground patchwork` báo thiếu gói | chưa cài Patchwork++ | `python -m pip install pypatchworkpp==1.4.1`, hoặc bỏ qua vì không bắt buộc |
| `git add` không thấy ảnh đã vẽ | `.gitignore` chặn ảnh ngoài `guide/` | cố ý như vậy: ảnh không cần nộp, báo cáo dùng số |

</details>

## Ghi công

- **Nhánh Robot:** cảnh MuJoCo, camera đầu robot G1 và khung LiDAR tổng hợp lấy từ repo mô phỏng robot `track4-sim-resources` của Track 4. Giao thức chấm depth theo KITTI. Mô hình bonus Depth Anything V2 Small (Apache-2.0).
- **Nhánh AV:** mã `av/lidarlab/` và trình xem `av/viewer/` lấy từ **AI20K-AV-SIM (tác giả: anh Mậu Dũng)**, MIT licence, "Copyright (c) 2026 av-sim contributors". Xem [`av/LICENSE`](av/LICENSE) và [`av/NOTICE`](av/NOTICE). Dữ liệu tổng hợp theo định dạng ONCE.
- Ảnh trong `guide/assets/` chụp từ hai công cụ trên hoặc vẽ bằng `tools/render_readme_figures.py`, phần lớn từ cảnh tổng hợp có seed; hai ảnh `vf-*.png` vẽ từ khung VinFast thật, thuộc thoả thuận bảo mật.

VinUniversity · AI20K · Track 4.

## Góp ý bài lab (30 giây)

- **L3** mở form, chọn **Track 4** và **L3 · Day22**. [Form góp ý K5](https://docs.google.com/forms/d/e/1FAIpQLSd8Mh7YkGEn-hnaePgbli4KqJ8-rkzCrFOIjr3YyCcrDs1UHA/viewform)
- **L4** gửi góp ý qua kênh lớp và ghi **L4 · Day22 · Track 4 · 3D Perception**.
