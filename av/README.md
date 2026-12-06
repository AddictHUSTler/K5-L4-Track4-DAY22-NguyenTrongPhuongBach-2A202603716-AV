# Day 22 · Nhận thức 3D từ LiDAR · Nhánh xe tự hành (AV)

**K5 L3L4 · Track 4 · Day 22 (08/12/2026) · Bài nộp cá nhân.** Xem [checkpoint](CHECKPOINTS.md), [quy tắc làm bài](RULES.md), [hướng dẫn nộp](SUBMISSION.md) và [rubric](RUBRIC.md).

Bạn sẽ tự viết các bước chính của một pipeline nhận thức LiDAR cổ điển cho xe tự hành: đổi trục toạ độ, tách mặt đường bằng RANSAC, gom cụm điểm, khớp hộp L-shape, tính IoU hộp xoay và chấm điểm bằng ghép cặp Hungarian. Sau đó bạn quét tham số, thử lỗi cảm biến, chọn cấu hình và viết báo cáo bằng số đo của chính bài.

```
điểm LiDAR → cắt vùng 50 m → RANSAC mặt đường → lọc độ cao → gom cụm (grid / DBSCAN) → hộp L-shape → lọc kích thước → so với nhãn
```

Dữ liệu mặc định là chuỗi ONCE tổng hợp sinh bằng mã, có nhãn, **không cần tải gì và không cần mạng**. Toàn bộ `python run_all.py all` chạy khoảng 50 giây trên CPU laptop.

Mở [hướng dẫn trực quan](guide/index.html) trong trình duyệt để xem hình minh hoạ, kể cả khi offline.

Mã lab được lấy từ AI20K-AV-SIM (tác giả: anh Mậu Dũng), MIT licence. Chi tiết các file lấy về nằm trong [NOTICE](NOTICE).

> Đây là tài liệu hỗ trợ học tập của Track 4: các con số và ngưỡng là khuyến nghị cho buổi lab, không phải yêu cầu đánh giá chính thức của chương trình.

## Bước 0 · Cài đặt (10 phút)

Mọi lệnh chạy **từ bên trong thư mục `av/`** (thư mục chứa file README này). Cần Python 3.10 đến 3.13.

### Bash trên macOS hoặc Linux

```bash
cd av
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q tests/test_reference.py   # 13 test của phần có sẵn phải PASS
python -m pytest -q tests/test_todos.py       # trên starter: các test báo NotImplementedError
```

### Windows PowerShell

```powershell
cd av
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q tests/test_reference.py
python -m pytest -q tests/test_todos.py
```

Nếu PowerShell chặn `Activate.ps1`, dùng `.\.venv\Scripts\python.exe` thay cho `python`.

## Trục toạ độ

ONCE (và dữ liệu VinFast cùng định dạng) ghi điểm LiDAR theo **trục cảm biến**: x sang trái, y ra sau, z lên trên. Pipeline làm việc trong **trục xe**: x tiến về trước, y sang trái, z lên trên.

| Trục | Trục cảm biến ONCE | Trục xe |
|---|---|---|
| x | sang trái | tiến về trước |
| y | ra sau | sang trái |
| z | lên trên | lên trên |
| Từ cảm biến sang xe | — | `x_xe = −y_cb`, `y_xe = x_cb`, tức quay một góc π/2 quanh z |
| Góc hướng (yaw) của hộp | `yaw_cb` | `yaw_xe = wrap(yaw_cb + π/2)` về khoảng (−π, π] |

Trong mã, `axes["yaw"]` là góc quay đó: π/2 cho ONCE, 0 cho KITTI (đã ở trục xe). Ví dụ: điểm cảm biến `(0, −10, 1)` (10 m phía trước) thành `(10, 0, 1)` trong trục xe.

## Danh sách TODO

| TODO | File · hàm | Bạn viết | Test (`tests/test_todos.py`) |
|---|---|---|---|
| 1 | `lidarlab/once.py` · `points_to_vehicle`, `box_to_vehicle` | Quay điểm và hộp từ trục cảm biến sang trục xe, gói yaw về (−π, π] | `test_todo1_*` |
| 2 | `lidarlab/ground.py` · `ransac_ground` | RANSAC trên tập ứng viên lấy theo bước, 3 điểm → mặt phẳng, đếm inlier, rồi khớp lại bằng bình phương tối thiểu; trả về pháp tuyến, `d`, độ cao từng điểm | `test_todo2_*` |
| 3 | `lidarlab/perception.py` · `dbscan` | DBSCAN trên mặt phẳng BEV (x, y) với `eps`, `min_pts`; bỏ cụm nhỏ hơn `min_cluster` | `test_todo3_*` |
| 4 | `lidarlab/perception.py` · `fit_lshape` | Quét góc trong [0, π/2), chiếu điểm, tính điểm "closeness", trả về `x, y, len, wid, yaw` | `test_todo4_*` |
| 5 | `lidarlab/perception.py` · `_clip`, `iou_bev` | Cắt đa giác Sutherland-Hodgman, IoU của hai hộp xoay trên BEV | `test_todo5_*` |
| 6 | `lidarlab/perception.py` · `evaluate_detections` | Ghép cặp Hungarian theo khoảng cách tâm (ngưỡng `max_dist`), tính precision, recall, mean IoU | `test_todo6_*` |
| 7 | `lidarlab/project.py` · `project_points` | Chiếu điểm LiDAR (trục xe) vào ảnh: `inv(cam_to_velo)`, méo radial-tangential OpenCV, mặt nạ bán kính đơn điệu, ma trận K | `test_todo7_*` |

Phần đã có sẵn và không cần sửa: `cluster_grid` (gom cụm theo ô lưới bằng union-find), `ransac_ground_js` (bản RANSAC giống hệt viewer trình duyệt), `hungarian`, bộ sinh dữ liệu tổng hợp, các hàm lỗi cảm biến.

Mỗi docstring nói rõ đầu vào, đầu ra và các bước. Chạy riêng test của một TODO, ví dụ:

```bash
python -m pytest -q tests/test_todos.py -k todo2
```

## Bước 1 · Trục toạ độ và mặt đường (40 phút)

1. Làm TODO 1, chạy `pytest -k todo1`.
2. Làm TODO 2. Số vòng lặp RANSAC cần để có xác suất `p` lấy được ít nhất một mẫu 3 điểm toàn inlier, khi tỉ lệ inlier là `w`:

   N = log(1 − p) / log(1 − w³)

   Trên dữ liệu tổng hợp, mặt đường chỉ chiếm khoảng 20–25% số điểm ứng viên (phần còn lại là nhà, cột, xe). Với w = 0,22 và p = 0,99, N ≈ 430. Vì vậy lab dùng **300 vòng** thay cho 100 của AV-SIM (xem mục "Ghi chú: số vòng RANSAC" bên dưới).
3. `pytest -k todo2` phải PASS.

## Bước 2 · Gom cụm, hộp và IoU (50 phút)

1. TODO 3 (`dbscan`), TODO 4 (`fit_lshape`), TODO 5 (`_clip`, `iou_bev`).
2. TODO 6 (`evaluate_detections`). Một nhãn chỉ được tính khi có ít nhất 5 điểm LiDAR nằm trong hộp, và chỉ chấm trong bán kính 50 m (bằng vùng cắt của pipeline, giống quy ước 50 m cho ô tô của nuScenes).
3. Chạy pipeline mặc định:

   ```bash
   python run_all.py pipeline --seed 0 --setting easy
   python run_all.py pipeline --seed 0 --setting hard --cluster dbscan
   ```

   Lệnh in số điểm và thời gian (ms) của từng giai đoạn, precision, recall, mean IoU, recall theo khoảng cách tâm 0,5 / 1 / 2 / 4 m, và FN/FP theo giai đoạn gây lỗi. Kết quả ghi vào `results.json`.

Cách đọc phân loại lỗi:

| Nhãn lỗi | Ý nghĩa |
|---|---|
| FN `ground` | Phần lớn điểm của vật bị coi là mặt đường |
| FN `cluster` | Còn điểm sau lọc độ cao nhưng không thành cụm |
| FN `size_filter` | Có cụm nhưng hộp bị loại vì kích thước |
| FN `box_or_merge` | Có hộp gần đó nhưng sai tâm quá ngưỡng, hoặc bị gộp với vật khác |
| FP `near_object` | Hộp thừa nằm sát một vật có nhãn (vật bị tách làm nhiều mảnh) |
| FP `clutter` | Hộp nằm trên vật không có nhãn: cột, tường, cây |

## Bước 3 · Quét tham số và chọn cấu hình (40 phút)

1. TODO 7 (`project_points`), rồi chạy cả hai bộ test:

   ```bash
   python -m pytest -q
   ```

2. Chạy toàn bộ thí nghiệm mặc định (khoảng 50 giây):

   ```bash
   python run_all.py all
   ```

   Lệnh ghi `results.json` (pipeline, so sánh hộp, lỗi theo giai đoạn trên seed 0–4, lỗi cảm biến, tóm tắt sweep) và `results/sweep.csv`. Sweep thử ngưỡng mặt đường {0,08; 0,15; 0,30} m × khoảng cách gom cụm (ô lưới {0,2; 0,3; 0,5} m, `eps` DBSCAN {0,3; 0,5; 0,8} m) trên seed 0–4, mức easy và hard.

3. **Quy tắc chọn cấu hình:** chọn trên seed 0–2 (dev), báo cáo trên seed 3–4 (held-out). Không chọn bằng số đo của seed 3–4.

   ```bash
   python run_all.py select
   ```

   Lệnh đọc `results/sweep.csv`, lấy cấu hình có F1 cao nhất trên seed 0–2 (F1 tính từ precision và recall trung bình) và in số đo của cấu hình đó trên seed 3–4. Bạn có thể dùng tiêu chí khác (ví dụ recall cao nhất với mean IoU ≥ 0,6), miễn là ghi rõ trong báo cáo và chỉ dùng seed 0–2 để chọn.

4. Lỗi cảm biến (đã có trong `all`, chạy riêng bằng `python run_all.py faults`): nhiễu Gauss 5/10/20 cm, rơi 25/50/75% điểm, mất một cung 90°.

5. Tuỳ chọn, so sánh tách mặt đường bằng Patchwork++ (không bắt buộc, không phải TODO):

   ```bash
   python -m pip install pypatchworkpp==1.4.1     # có wheel cho Python 3.8–3.13 trên mac arm64, Windows, Linux
   python run_all.py pipeline --ground patchwork --key pipeline_patchwork
   ```

   Nếu chưa cài, lệnh báo `[skip]` và thoát, không làm hỏng `results.json`.

## Bước 4 · Xem trên trình duyệt (tuỳ chọn, 10 phút)

```bash
python run_all.py viewer
```

Lệnh sinh một chuỗi tổng hợp vào `runs/` và in đường dẫn. Mở `viewer/realdata.html` bằng Chrome, Edge hoặc Firefox (bấm đúp, không cần server), bấm nút chọn thư mục và chọn thư mục vừa in. Trang đọc file ngay trên máy, không tải lên đâu cả. Bạn cũng có thể mở thư mục dữ liệu ONCE của mình theo cách này; không commit dữ liệu đó hay ảnh chụp màn hình của nó.

## Câu hỏi báo cáo

Sao chép [`report_template.md`](report_template.md) thành `report.md` ở thư mục `av/`, trả lời bằng số đo trong `results.json` và `results/sweep.csv`.

1. **Giai đoạn nào gây nhiều lỗi nhất?** Dùng FN theo giai đoạn và FP theo loại (seed 0–4, easy và hard). Vì sao precision thấp dù recall cao?
2. **Ngưỡng mặt đường và khoảng cách gom cụm ảnh hưởng thế nào?** Dùng sweep. Tham số nào thay đổi kết quả nhiều hơn? Khoảng cách gom cụm nhỏ và lớn gây ra loại lỗi nào?
3. **Grid hay DBSCAN?** So tốc độ (ms/frame) và chất lượng (P, R, mean IoU) ở cấu hình gần nhau.
4. **L-shape hay hộp thẳng trục (AABB)?** So mean IoU ở easy và hard. Khi nào L-shape không giúp?
5. **Cái gì hỏng khi có lỗi cảm biến** (hoặc trên dữ liệu thật nếu làm bonus)? Lỗi nào làm recall giảm mạnh nhất?
6. **Đề xuất cấu hình** chọn theo quy tắc seed 0–2, kèm số đo held-out trên seed 3–4, và **một rủi ro còn lại** khi đưa pipeline này lên xe thật.

## Bonus (+10)

Chọn một trong hai:

- **Dữ liệu thật:** chạy trên một chuỗi ONCE-style thật (VinFast nếu bạn được cấp theo NDA, hoặc ONCE công khai) và so với dữ liệu tổng hợp. Dữ liệu được đọc từ đường dẫn bạn đưa vào, không chép vào repo:

  ```bash
  python run_all.py pipeline --seq "$VF_ROOT/sequence_01" --labels "$VF_LABELS/sequence_01" --frames 20
  ```

  Kết quả tổng hợp ghi vào `runs/real_summary.json` (đã bị `.gitignore`). Trong báo cáo **chỉ ghi số tổng hợp** (P, R, mean IoU, FN theo giai đoạn, thời gian). Không commit file dữ liệu, điểm, nhãn, ảnh hay biểu đồ vẽ từ khung hình VinFast.

- **Tiêu chí L-shape khác:** cài thêm tiêu chí `"variance"` hoặc `"area"` cho `fit_lshape` và so mean IoU với `"closeness"` trên cùng các cụm.

## Ghi chú: số vòng RANSAC

AV-SIM dùng 100 vòng. Khi kiểm thử lab trên 60 khung hình tổng hợp (easy/hard, nhiều seed), với điều kiện "sai" là pháp tuyến lệch hơn 1° hoặc `d` lệch hơn 5 cm so với mặt đường thật:

| Số vòng | Khung hình sai | Sai số lớn nhất của `d` | Thời gian / khung |
|---|---|---|---|
| 100 | 1/60 | 0,055 m | khoảng 2 ms |
| 300 | 0/60 | 0,018 m | khoảng 6 ms |

Lab đặt mặc định 300 (`PIPELINE_DEFAULTS["ground"]["iters"]`). Có thể thử lại bằng `--ground-iters 100`.

## Công nghệ mới (12/2026)

Phần này để đọc và thảo luận, không cần cài.

- **Patchwork++** (`pypatchworkpp` 1.4.1, 23/05/2026, giấy phép BSD-2): tách mặt đường theo nhiều vùng đồng tâm thay vì một mặt phẳng duy nhất, nên chịu được dốc và mặt đường cong tốt hơn RANSAC một mặt phẳng. Có wheel cho Python 3.8–3.13 trên mac arm64, Windows, Linux; chưa có cho Python 3.14.
- **Quy ước chấm điểm nuScenes:** ghép theo khoảng cách tâm với các ngưỡng 0,5 / 1 / 2 / 4 m; giới hạn 50 m cho ô tô. Lab báo recall ở cả bốn ngưỡng.
- **Bộ phát hiện học sâu:** OpenPCDet cần CUDA, spconv và các op phải biên dịch, không hợp cho lab CPU. mmdet3d gần như không còn được bảo trì (bản cuối v1.4.0, 01/2024). Hãy thảo luận khác biệt giữa pipeline cổ điển và mô hình học sâu, không cần cài.
- **Công cụ xem 3D tuỳ chọn:** Open3D 0.20.0 (16/09/2026, không có wheel cho Mac Intel); rerun-sdk 0.45.0 (cần Python ≥ 3.11, nên ghim phiên bản).
- **Chưa kiểm chứng:** kết quả SOTA LiDAR năm 2026, các mô hình 3D open-vocabulary, độ trễ trên CPU của các mô hình đó, và ngưỡng IoU của KITTI. Lab không đưa ra con số nào cho các mục này.

## Nguồn

Mã trong `lidarlab/` và trình xem `viewer/` lấy từ AI20K-AV-SIM (tác giả: anh Mậu Dũng), MIT licence, "Copyright (c) 2026 av-sim contributors". Xem [LICENSE](LICENSE) và [NOTICE](NOTICE).

## Góp ý bài lab (30 giây)

- **L3** mở form, chọn **Track 4** và **L3 · Day22**. [Form góp ý K5](https://docs.google.com/forms/d/e/1FAIpQLSd8Mh7YkGEn-hnaePgbli4KqJ8-rkzCrFOIjr3YyCcrDs1UHA/viewform)
- **L4** gửi góp ý qua kênh lớp và ghi **L4 · Day22 · Track 4 · 3D Perception**.
