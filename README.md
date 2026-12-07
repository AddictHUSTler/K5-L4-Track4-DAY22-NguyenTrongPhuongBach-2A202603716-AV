<p align="center">
  <img src="docs/assets/hero.svg" alt="Nhận thức 3D từ pixel đến box · Track 4 · Day 22" width="100%">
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
| <img src="docs/assets/sim-g1.png" alt="Robot Unitree G1 trong phòng MuJoCo" width="420"> | <img src="docs/assets/avsim-data.png" alt="Chuỗi LiDAR tổng hợp có nhãn trong trình xem AV-SIM" width="420"> |
| <img src="docs/assets/robot-depth.png" alt="Ảnh camera, depth thật, depth dự đoán và đám mây điểm" width="420"> | <img src="docs/assets/av-bev.png" alt="Box L-shape nhìn từ trên xuống, không lỗi và mất 75% điểm" width="420"> |
| Ảnh → depth → đám mây điểm 3D. Depth Anything V2 Small, căn trong không gian disparity: AbsRel 0,061 | Cùng một khung: không lỗi bắt 9/9 xe, mất 75% điểm LiDAR thì còn 0/8 |

Ảnh chụp từ hai công cụ mô phỏng của Track 4: trình xem robot `track4-sim-resources` và AI20K-AV-SIM (tác giả: anh Mậu Dũng). Hai hàng trên là dữ liệu tổng hợp, bạn dùng đúng loại này trong lab.

## Chọn nhánh

| | Nhánh Robot | Nhánh xe tự hành (AV) |
|---|---|---|
| Thư mục | [`src/robot/`](src/robot/README.md) | [`src/av/`](src/av/README.md) |
| Nội dung | Depth từ camera đầu robot (cảnh MuJoCo trong nhà) + LiDAR: back-project, chiếu z-buffer, metric depth, căn scale/shift, RANSAC mặt đất, DBSCAN, chấm box | Pipeline LiDAR cổ điển trên chuỗi ONCE tổng hợp: đổi trục, RANSAC mặt đường, gom cụm grid/DBSCAN, hộp L-shape, IoU hộp xoay, ghép Hungarian, lỗi cảm biến |
| Số TODO | 9 | 8 |
| Nguồn mã | Repo mô phỏng robot `track4-sim-resources` của Track 4 | AI20K-AV-SIM (tác giả: anh Mậu Dũng), MIT licence, xem [`src/av/NOTICE`](src/av/NOTICE) |
| Bonus (+10) | Depth Anything V2 hoặc KITTI / VinFast | Chuỗi ONCE-style thật, tiêu chí L-shape khác, cờ tin cậy hoặc lưới chiếm dụng |
| Tên fork | [Mẫu tên Robot](SUBMISSION.md#tên-repo) | [Mẫu tên AV](SUBMISSION.md#tên-repo) |

Gợi ý chọn: thích camera, depth, robot trong nhà → **Robot**. Thích LiDAR xe, box xoay, đánh giá detection → **AV**. Không nhánh nào dễ hơn hẳn. Rubric mỗi nhánh đều 100 điểm: 30 code TODO · 15 file kết quả · 15 quét và chọn thiết lập · 40 báo cáo, cộng bonus +10.

> Đây là tài liệu hỗ trợ học tập của Track 4: các con số và ngưỡng là khuyến nghị cho buổi lab, không phải yêu cầu đánh giá chính thức của chương trình.

## Bước 0 · Fork và clone

1. Mở link repo Student Day 22 mà Key Coach gửi trước buổi lab và bấm **Fork** về tài khoản GitHub của bạn.
2. Đặt tên theo mẫu của nhánh đã chọn. Dùng level thực tế của bạn (`L3` hoặc `L4`) và để fork ở chế độ **public**.
3. Mở fork, chọn **Code → HTTPS** và sao chép URL. Thay `TAI_KHOAN` và `TEN_FORK` bằng thông tin của fork khi chạy lệnh.

Trên Windows, chọn thư mục clone có đường dẫn ngắn và có quyền ghi, ví dụ `D:\Labs`. Đường dẫn quá sâu có thể làm pip báo `WinError 206` khi cài gói vào `.venv`.

```bash
git clone https://github.com/TAI_KHOAN/TEN_FORK.git
cd TEN_FORK
git remote get-url origin
```

`origin` phải là URL fork của bạn. Chạy `cd src/robot` hoặc `cd src/av`, rồi làm theo README của nhánh để tạo môi trường và chạy lab. Bạn có thể mở [hướng dẫn trực quan](docs/index.html) bằng trình duyệt.

## Lịch buổi học (3 giờ)

**Nhánh Robot**

```mermaid
flowchart LR
    S["0:00 Cài đặt<br/>7 test có sẵn PASS"] --> C["0:10 Camera<br/>TODO 1–2"]
    C --> D["0:35 Depth, stereo và TUM<br/>TODO 3–4, 8–9"]
    D --> L["1:25 LiDAR<br/>TODO 5–7"]
    L --> W["2:05 Quét tham số<br/>chọn seed 0–4, báo 5–9"]
    W --> R["2:30 Báo cáo<br/>verify.py --rerun"]
```

**Nhánh AV**

```mermaid
flowchart LR
    S["0:00 Cài đặt<br/>13 test có sẵn PASS"] --> G["0:10 Trục + mặt đường<br/>TODO 1–2"]
    G --> B["0:50 Cụm, hộp, IoU<br/>TODO 3–6"]
    B --> A["1:40 TODO 7–8<br/>run_all all + select"]
    A --> R["2:20 Báo cáo<br/>verify.py --rerun"]
```

Xem [cách chạy mã](src/README.md), các mốc và cách tự kiểm của [Robot](CHECKPOINTS.md#robot) hoặc [AV](CHECKPOINTS.md#av).

## Tài liệu từng nhánh

| | Robot | AV |
|---|---|---|
| Hướng dẫn | [README](src/robot/README.md) | [README](src/av/README.md) |
| Checkpoint 3 giờ | [CHECKPOINTS](CHECKPOINTS.md#robot) | [CHECKPOINTS](CHECKPOINTS.md#av) |
| Rubric (100) | [RUBRIC](RUBRIC.md#robot) | [RUBRIC](RUBRIC.md#av) |
| Nộp bài | [SUBMISSION](SUBMISSION.md#robot) | [SUBMISSION](SUBMISSION.md#av) |
| Quy tắc riêng | [RULES](src/robot/RULES.md) | [RULES](src/av/RULES.md) |

## Luật chơi

Bản đầy đủ: [quy tắc chung](RULES.md) và quy tắc riêng của nhánh.

> [!IMPORTANT]
> - **Chọn trên tập tuning, báo trên tập giữ lại.** Robot: chọn trên seed 0–4, báo seed 5–9. AV: chọn trên seed 0–2, báo seed 3–4. Chọn bằng chính tập báo cáo thì số đo lạc quan hơn thực tế.
> - Lấy số đo thực nghiệm từ tệp kết quả do mã nộp sinh ra. Riêng phép tính tay ở Q7 nhánh AV, ghi cách tính trong báo cáo. Giữ nguyên tệp kết quả, test, checker, seed và lưới quét bắt buộc.
> - **Chỉ dùng VinFast khi chương trình cấp quyền.** Trong bài nộp chỉ ghi số tổng hợp, ví dụ precision, recall hoặc mean IoU. Giữ ảnh, điểm, nhãn và hình vẽ từ VinFast ngoài repo.
> - **Đọc dữ liệu thật từ đường dẫn ngoài repo** (`VF_ROOT`, `VF_LABELS`, `--kitti-root`). Không chép KITTI, ONCE hay VinFast vào repo, không xoá các dòng chặn trong `.gitignore`.
> - Không commit token, mật khẩu hay khoá API (kể cả token Hugging Face).

## Nộp bài

Chỉ nộp **một** nhánh. Lưu báo cáo tại `report/individual/MSSV_HoTen.md` và đẩy tệp theo [hướng dẫn nộp](SUBMISSION.md). Nếu còn thiếu phần nào, xem [cách nộp bài chưa hoàn thành](SUBMISSION.md#nộp-bài-chưa-hoàn-thành). Gửi URL fork **public** qua **LMS, mục Day 22**, trước **23:59 ngày 08/12/2026, giờ Việt Nam (UTC+7)**.

## Bản đồ repo

```text
README.md             trang này
CHECKPOINTS.md       mốc làm bài của Robot và AV
RUBRIC.md            tiêu chí chấm theo nhánh
RULES.md              quy tắc chung cho cả hai nhánh
SUBMISSION.md        tên repo, file cần nộp và lệnh kiểm
docs/index.html      hướng dẫn trực quan cho hai nhánh
src/README.md        cách chạy mã của hai nhánh
src/robot/           mã Robot, test, run_all.py và verify.py
src/av/              mã AV, test, run_all.py và verify.py
report/individual/   mẫu Robot, AV và báo cáo cá nhân MSSV_HoTen.md
```

<details>
<summary><b>Lỗi thường gặp</b></summary>

| Triệu chứng | Nguyên nhân | Cách gỡ |
|---|---|---|
| `No such file or directory: requirements.txt` | chạy ở thư mục gốc | `cd src/robot` hoặc `cd src/av` trước |
| `WinError 206` khi cài gói | đường dẫn đến môi trường quá dài | clone lại vào thư mục ngắn như `D:\Labs` rồi tạo môi trường mới |
| PowerShell chặn `Activate.ps1` | chính sách chạy script của Windows | dùng thẳng `.\.venv\Scripts\python.exe` thay cho `python` |
| Test TODO báo `NotImplementedError` | chưa làm TODO đó | bình thường trên starter, làm xong TODO thì test chuyển PASS |
| `ModuleNotFoundError: perc3d` / `lidarlab` | chạy script từ sai thư mục | chạy lệnh cài đặt và test trong thư mục nhánh. Khi nộp, quay về gốc theo [hướng dẫn nộp](SUBMISSION.md#về-thư-mục-gốc) |
| `pytest: command not found` (nhánh AV) | shell chưa nhận môi trường | chạy `python -m pytest -q` bằng Python của `.venv` |
| `verify.py --rerun` báo kết quả không khớp | tệp kết quả cũ hoặc đã bị sửa | Vào thư mục nhánh, chạy `python run_all.py all`, cập nhật báo cáo rồi chạy `python verify.py --rerun` |
| Bonus `--predictor hf` báo thiếu `torch` | chưa cài gói bonus | `python -m pip install torch transformers` (vài trăm MB) |
| `--ground patchwork` báo thiếu gói | chưa cài Patchwork++ | `python -m pip install pypatchworkpp==1.4.1`, hoặc bỏ qua vì không bắt buộc |
| `git add` không thấy ảnh đã vẽ | `.gitignore` chặn ảnh ngoài `docs/` | cố ý như vậy: ảnh không cần nộp, báo cáo dùng số |

</details>

## Ghi công

- **Nhánh Robot:** cảnh MuJoCo, camera đầu robot G1 và khung LiDAR tổng hợp lấy từ repo mô phỏng robot `track4-sim-resources` của Track 4. Giao thức chấm depth theo KITTI. Mô hình bonus Depth Anything V2 Small (Apache-2.0).
- **Nhánh AV:** mã `src/av/lidarlab/` và trình xem `src/av/viewer/` lấy từ **AI20K-AV-SIM (tác giả: anh Mậu Dũng)**, MIT licence, "Copyright (c) 2026 av-sim contributors". Xem [`src/av/LICENSE`](src/av/LICENSE) và [`src/av/NOTICE`](src/av/NOTICE). Dữ liệu tổng hợp theo định dạng ONCE.
- Ảnh trong `docs/assets/` minh họa bằng cảnh mô phỏng. Mẫu RGB-D công khai của Robot có ghi công riêng tại [giấy phép mẫu TUM](src/robot/tum_sample/LICENSE.md).

VinUniversity · AI20K · Track 4.

[Góp ý bài lab (30 giây)](https://docs.google.com/forms/d/e/1FAIpQLSd8Mh7YkGEn-hnaePgbli4KqJ8-rkzCrFOIjr3YyCcrDs1UHA/viewform)
