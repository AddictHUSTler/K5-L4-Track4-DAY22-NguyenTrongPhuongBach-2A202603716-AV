<p align="center">
  <img src="../../docs/assets/hero.svg" alt="Nhận thức 3D từ pixel đến box · Track 4 · Day 22" width="100%">
</p>

<p align="center">
  <img alt="Nhánh" src="https://img.shields.io/badge/nh%C3%A1nh-AV-2e548a?style=flat-square">
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-1a3355?style=flat-square">
  <img alt="TODO" src="https://img.shields.io/badge/TODO-8-c83538?style=flat-square">
  <img alt="Phần cứng" src="https://img.shields.io/badge/CPU-offline-2f8f5b?style=flat-square">
  <img alt="Nguồn" src="https://img.shields.io/badge/code-AI20K--AV--SIM%20%C2%B7%20MIT-667085?style=flat-square">
</p>

<h3 align="center">Từ đám mây điểm LiDAR đến hộp xe xoay,<br><em>và biết chính xác giai đoạn nào làm hỏng kết quả.</em></h3>

# Day 22 · Nhận thức 3D từ LiDAR · Nhánh xe tự hành (AV)

**K5 L3L4 · Track 4 · Day 22 (08/12/2026) · Bài nộp cá nhân.** Xem [checkpoint](../../CHECKPOINTS.md#av), [quy tắc làm bài](RULES.md), [hướng dẫn nộp](../../SUBMISSION.md#av) và [rubric](../../RUBRIC.md#av).

Bạn sẽ tự viết các bước chính của một pipeline nhận thức LiDAR cổ điển cho xe tự hành: đổi trục toạ độ, tách mặt đường bằng RANSAC, gom cụm điểm, khớp hộp L-shape, tính IoU hộp xoay và chấm điểm bằng ghép cặp Hungarian. Sau đó bạn quét tham số, thử lỗi cảm biến, chọn cấu hình và viết báo cáo bằng số đo của chính bài.

```
điểm LiDAR → cắt vùng 50 m → RANSAC mặt đường → lọc độ cao → gom cụm (grid / DBSCAN) → hộp L-shape → lọc kích thước → so với nhãn
```

Dữ liệu mặc định là chuỗi ONCE tổng hợp có nhãn. Sau khi cài thư viện, bạn chạy được offline. Lệnh `python run_all.py all` có thể mất vài phút trên CPU.

Mở [hướng dẫn trực quan](../../docs/av/index.html) trong trình duyệt để xem hình minh hoạ, kể cả khi offline.

| Chuỗi LiDAR tổng hợp có nhãn | Chiếu điểm LiDAR lên ảnh camera (TODO 7) |
|---|---|
| <img src="../../docs/assets/avsim-data.png" alt="Trình xem AV-SIM: đám mây điểm, hộp 3D và dải ảnh camera" width="420"> | <img src="../../docs/assets/avsim-camera.png" alt="Ảnh camera cam01 có điểm LiDAR và hộp chiếu lên" width="420"> |

Ảnh chụp từ AI20K-AV-SIM (tác giả: anh Mậu Dũng) trên chuỗi tổng hợp kiểu ONCE, cùng loại dữ liệu bạn dùng trong lab.

## Lịch 3 giờ

```mermaid
flowchart LR
    S["0:00 Cài đặt<br/>13 test có sẵn PASS"] --> G["0:10 Trục + mặt đường<br/>TODO 1–2"]
    G --> B["0:50 Cụm, hộp, IoU<br/>TODO 3–6"]
    B --> A["1:40 TODO 7–8<br/>run_all all + select"]
    A --> R["2:20 Báo cáo<br/>verify.py --rerun"]
```

> [!IMPORTANT]
> - Chọn cấu hình trên seed **0–2**, báo số held-out trên seed **3–4**.
> - Lấy số đo thực nghiệm từ `results.json` và `results/*.csv`. Ghi phép tính tay riêng ở Q7. Giữ nguyên tệp kết quả, test, checker, seed và lưới quét bắt buộc.
> - **Chỉ đọc VinFast từ đường dẫn ngoài repo khi đã được cấp quyền.** Trong báo cáo chỉ ghi số tổng hợp.

Mã lab được lấy từ AI20K-AV-SIM (tác giả: anh Mậu Dũng), MIT licence. Chi tiết các file lấy về nằm trong [NOTICE](NOTICE).

> Số đo mẫu trong hướng dẫn dùng để tự kiểm. Xem [rubric AV](../../RUBRIC.md#av) để biết cách tính điểm và các trường hợp áp trần điểm.

## Bước 0 · Cài đặt (10 phút)

Cài đặt, chạy thí nghiệm và test trong `src/av/` bằng Python 3.10 đến 3.13. Khi nộp, quay về gốc theo [hướng dẫn nộp](../../SUBMISSION.md#về-thư-mục-gốc).

### Bash trên macOS hoặc Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q tests/test_reference.py   # 13 test của phần có sẵn phải PASS
python -m pytest -q tests/test_todos.py       # trên starter: các test báo NotImplementedError
```

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q tests/test_reference.py
python -m pytest -q tests/test_todos.py
```

Sau khi tạo `.venv`, nếu PowerShell chặn `Activate.ps1`, chạy các lệnh cài gói và test bằng `.\.venv\Scripts\python.exe`. Ví dụ, để tự kiểm TODO 1, chạy `.\.venv\Scripts\python.exe -m pytest -k todo1`.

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
| 8 | `lidarlab/fusion.py` · `iou_2d` | IoU của hai hộp ảnh 2D `(x1, y1, x2, y2)`: giao, hợp, trả 0 khi không giao hoặc hộp suy biến | `test_todo8_iou_2d_known_answers` |

Phần đã có sẵn và không cần sửa: `cluster_grid` (gom cụm theo ô lưới bằng union-find), `ransac_ground_js` (bản RANSAC giống hệt viewer trình duyệt), `hungarian`, bộ sinh dữ liệu tổng hợp, các hàm lỗi cảm biến.

Mỗi docstring nói rõ đầu vào, đầu ra và các bước. Chạy riêng test của một TODO, ví dụ:

```bash
python -m pytest -q tests/test_todos.py -k todo2
```

## Bước 1 · Trục toạ độ và mặt đường (40 phút)

1. Làm TODO 1, chạy `python -m pytest -k todo1`.
2. Làm TODO 2. Số vòng lặp RANSAC cần để có xác suất `p` lấy được ít nhất một mẫu 3 điểm toàn inlier, khi tỉ lệ inlier là `w`:

   N = log(1 − p) / log(1 − w³)

   Với w = 0,22 và p = 0,99, công thức cho N ≈ 430. Lab mặc định dùng 300 vòng vì mức này đã đạt trên 60 khung thử, như bảng ở mục [số vòng RANSAC](#ghi-chú-số-vòng-ransac).
3. `python -m pytest -k todo2` phải PASS.

<p align="center">
  <img src="../../docs/assets/avsim-ground.png" alt="AV-SIM: đám mây điểm sau khi bỏ mặt đường" width="80%">
</p>

Sau khi bỏ mặt đường, chỉ còn điểm của xe, nhà, cột và cây. Ngưỡng RANSAC quá cao sẽ xoá luôn phần thấp của xe (FN `ground`), quá thấp thì mặt đường dốc còn sót lại thành cụm rác.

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

1. Làm TODO 7 (`project_points`) và TODO 8 (`iou_2d` trong `lidarlab/fusion.py`), rồi chạy các test. Nếu chưa làm Bonus C, pytest báo `skipped` cho test đó.

   ```bash
   python -m pytest -q
   ```

2. Chạy các thí nghiệm bắt buộc. Chờ lệnh chạy xong trước khi chuyển sang bước chọn cấu hình.

   ```bash
   python run_all.py all
   ```

   Lệnh ghi `results.json` (pipeline, so sánh hộp, lỗi theo giai đoạn trên seed 0–4, lỗi cảm biến, tóm tắt sweep) và `results/sweep.csv`. Sweep thử ngưỡng mặt đường {0,08; 0,15; 0,30} m × khoảng cách gom cụm (ô lưới {0,2; 0,3; 0,5} m, `eps` DBSCAN {0,3; 0,5; 0,8} m) trên seed 0–4, mức easy và hard.

   Lệnh cũng tạo `results/extrinsic.csv`, `results/fusion.csv` và mục `latency` trong `results.json` để trả lời Q7–Q8.

3. **Quy tắc chọn cấu hình:** chọn trên seed 0–2 (dev), báo cáo trên seed 3–4 (held-out). Không chọn bằng số đo của seed 3–4.

   ```bash
   python run_all.py select
   ```

   Lệnh đọc `results/sweep.csv`, lấy cấu hình có F1 cao nhất trên seed 0–2 (F1 tính từ precision và recall trung bình) và in số đo của cấu hình đó trên seed 3–4. Bạn có thể dùng tiêu chí khác (ví dụ recall cao nhất với mean IoU ≥ 0,6), miễn là ghi rõ trong báo cáo và chỉ dùng seed 0–2 để chọn.

4. Lỗi cảm biến (đã có trong `all`, chạy riêng bằng `python run_all.py faults`): nhiễu Gauss 5/10/20 cm, rơi 25/50/75% điểm, mất một cung 90°.

   <p align="center">
     <img src="../../docs/assets/av-bev.png" alt="Hộp L-shape nhìn từ trên xuống: không lỗi và mất 75% điểm" width="100%">
   </p>

   Hai hình nhìn từ trên xuống minh họa tác động của việc mất 75% số điểm LiDAR. Nét đứt xanh là nhãn, nét đỏ là hộp L-shape. Khi cụm còn quá ít điểm, bộ lọc kích thước có thể loại cụm.

   Khi trả lời Q5, lấy recall từ `results.json["faults"]`. Phép đo Q5 giữ cùng tập nhãn cho mọi điều kiện lỗi. Trong lượt chạy mẫu trên toàn bộ seed, recall giảm từ 0,833 xuống 0,425 khi mất 75% số điểm.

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

Chép [mẫu AV](../../report/individual/av_template.md) vào `report/individual/MSSV_HoTen.md` tính từ gốc repo. Giữ tám tiêu đề đánh số và trả lời Q1–Q8 bằng số đo trong `results.json` và `results/*.csv` của nhánh AV. Ở Q7, giữ hai nhãn trong mẫu và ghi số ngay sau mỗi nhãn. Dùng cùng cách ghi tỉ lệ trong mỗi bảng. Phần Bonus để trống nếu không làm. Chỉ trả lời Q5b nếu làm Bonus C.

1. **Giai đoạn nào gây nhiều lỗi nhất?** Dùng FN theo giai đoạn và FP theo loại (seed 0–4, easy và hard). Vì sao precision thấp dù recall cao?
2. **Ngưỡng mặt đường và khoảng cách gom cụm ảnh hưởng thế nào?** Dùng sweep. Tham số nào thay đổi kết quả nhiều hơn? Khoảng cách gom cụm nhỏ và lớn gây ra loại lỗi nào?
3. **Grid hay DBSCAN?** So tốc độ (ms/frame) và chất lượng (P, R, mean IoU) ở cấu hình gần nhau.
4. **L-shape hay hộp thẳng trục (AABB)?** So mean IoU ở easy và hard. Khi nào L-shape không giúp?
5. **Lỗi cảm biến:** dùng `results.json["faults"]` trên dữ liệu tổng hợp để xác định lỗi làm recall giảm mạnh nhất. Nếu làm bonus với dữ liệu thật, bổ sung phần so sánh.
6. **Đề xuất cấu hình** chọn theo quy tắc seed 0–2, kèm số đo held-out trên seed 3–4, và **một rủi ro còn lại** khi đưa pipeline này lên xe thật.
7. **Lệch ngoại tham số camera làm hỏng gì?** Tính tay yaw 2° ở 30 m ≈ 30·tan 2° ≈ 1,05 m, rồi so với lệch pixel và IoU 2D trong `results/extrinsic.csv`. Vì sao quay 2–5° hại hơn tịnh tiến 0,1–0,2 m?
8. **Hợp nhất camera và LiDAR đổi precision và recall bao nhiêu?** Dùng `results/fusion.csv` cho phạm vi trong tầm nhìn camera và giải thích giả định của camera mô phỏng. Báo độ trễ p50/p95 của grid và DBSCAN từ `results.json`.

Bonus C có thêm **Q5b** về lỗi mà cờ tin cậy phát hiện được và tỉ lệ báo động giả trên dữ liệu sạch.

Chạy `python verify.py` để kiểm nhanh test và các tệp. Trước khi nộp, chạy `python verify.py --rerun` để đối chiếu các kết quả tất định, gồm đủ 180 dòng sweep và số đo lỗi cảm biến cho Q5. Lượt này có thể mất vài phút trên CPU. Xem [hướng dẫn nộp](../../SUBMISSION.md#av).

## Bonus (+10)

Chọn một trong bốn (tối đa +10):

- **Dữ liệu thật:** chạy trên một chuỗi ONCE-style thật (VinFast nếu bạn được cấp theo NDA, hoặc ONCE công khai) và so với dữ liệu tổng hợp. Dữ liệu được đọc từ đường dẫn bạn đưa vào, không chép vào repo:

  ```bash
  python run_all.py pipeline --seq "DUONG_DAN_CHUOI" --labels "DUONG_DAN_NHAN" --frames 20
  ```

  Nếu chuỗi có sẵn thư mục nhãn hoặc chưa được cấp nhãn, bỏ `--labels`. Chương trình in số khung có nhãn trên tổng số khung. P/R/mIoU chỉ tính trên khung có nhãn và hiện `N/A` nếu chưa có nhãn. Khi đó bạn vẫn xem được số hộp và thời gian xử lý. Dùng chuỗi có nhãn nếu muốn so chất lượng phát hiện với dữ liệu tổng hợp.

  Kết quả tổng hợp nằm ở `runs/real_summary.json`. Khi dùng VinFast, chỉ đưa số tổng hợp vào báo cáo. Giữ dữ liệu và mọi ảnh hoặc biểu đồ từ khung VinFast ngoài repo.

- **Tiêu chí L-shape khác:** cài thêm tiêu chí `"variance"` hoặc `"area"` cho `fit_lshape` và so mean IoU với `"closeness"` trên cùng các cụm.
- **Bonus C · cờ tin cậy:** cài `reliability_flag` trong `lidarlab/reliability.py` (NORMAL / DEGRADED / UNRELIABLE từ giữ điểm, tỉ lệ inlier mặt đường, tỉ lệ khớp camera). Chạy riêng `python run_all.py reliability` sau `python run_all.py all`. Lệnh này chọn ngưỡng trên seed 0–2, báo tỉ lệ cờ trên seed 3–4 và ghi `results/reliability.csv` cùng mục `reliability` trong `results.json`. Nếu sửa mã ảnh hưởng đến Bonus C, chạy lại lệnh này trước khi nộp. Đây là bộ giám sát heuristic, không phải chứng nhận an toàn.
- **Bonus D · lưới chiếm dụng:** dùng `lidarlab/occupancy.py` (`occupancy_grid`, ô UNKNOWN / FREE / OCCUPIED) dựng lưới từ khung LiDAR và so ô bị chiếm với hộp nhãn.

## Ngoại tham số, hợp nhất camera và độ trễ

Đây là ba thí nghiệm bắt buộc cho Q7–Q8. Lệnh `python run_all.py all` đã chạy cả ba. Dùng các lệnh dưới đây nếu cần chạy riêng từng thí nghiệm.

```bash
python run_all.py extrinsic
python run_all.py fusion
python run_all.py latency
```

- **Lệch ngoại tham số** (`results/extrinsic.csv`): thêm vào camera một phép quay quanh trục y (yaw) và một tịnh tiến, lưới `dt` {0; 0,1; 0,2} m × yaw {0; 2; 5}°. Đo lệch pixel trung vị, IoU 2D giữa hộp chiếu đúng và hộp chiếu lệch. Mẫu easy: (0,1 m, 2°) lệch khoảng 40 px, IoU 0,44; (0,2 m, 5°) lệch khoảng 97 px, IoU 0,17. Lệch pixel gần như không đổi theo khoảng cách khi yaw là lỗi chính, nhưng lệch trên mặt đất tăng theo khoảng cách (yaw 2° ở 30 m ≈ 30·tan 2° ≈ 1,05 m).
- **Hợp nhất muộn camera và LiDAR** (`lidarlab/fusion.py`, `results/fusion.csv`): hộp camera (2D) khớp tham lam một-một với hộp LiDAR chiếu lên ảnh bằng `iou_2d` ≥ 0,3. Hộp LiDAR trong tầm nhìn camera mà không có camera xác nhận bị bỏ; hộp ngoài tầm nhìn được giữ nguyên. Mẫu easy, chỉ trong tầm nhìn camera: precision 0,087 → 0,923, recall 0,846 → 0,780. **Camera ở đây lạc quan:** hộp camera sinh từ nhãn thật cộng nhiễu pixel và tỉ lệ bỏ sót, không có phát hiện sai, nên precision tăng mạnh hơn camera thật.
- **Độ trễ** (`results.json["latency"]`): p50 và p95 (ms/khung) cho grid và DBSCAN, easy và hard, trên máy của bạn. Mẫu: grid khoảng 16–21 ms, DBSCAN khoảng 40–52 ms (p50), p95 cao hơn vài ms. Chỉ so sánh trên cùng một máy.

Căn cứ và lưu ý: hợp nhất muộn theo IoU 2D là ý tưởng của VaLID (arXiv 2409.15529, kiểm chứng phát hiện LiDAR bằng camera để giảm dương tính giả) và LCF3D (arXiv 2601.09812, hợp nhất muộn LiDAR–RGB, kèm khớp vùng nón/frustum). Lưu ý an ninh: bộ phát hiện kết hợp camera và LiDAR vẫn có thể bị tấn công khi kẻ tấn công vượt qua kiểm tra frustum (USENIX Security 2022, "frustum attack"); hợp nhất không phải bảo đảm an toàn. Lab chưa đối chiếu chi tiết các bài này với mã; hãy đọc nguồn gốc trước khi trích số.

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

## Mở rộng: AI20K-AV-SIM làm được gì thêm

Hai kịch bản dưới đây có trong AI20K-AV-SIM, không thuộc phần chấm điểm. Chúng giúp trả lời câu 6 (rủi ro còn lại khi lên xe thật).

| Hai nhân chứng: ghép hai cảm biến bằng Kalman | Xe ma: camera và LiDAR bất đồng |
|---|---|
| <img src="../../docs/assets/avsim-fusion.png" alt="AV-SIM: kịch bản Hai nhân chứng, ghép hai cảm biến bằng bộ lọc Kalman" width="420"> | <img src="../../docs/assets/avsim-ghost.png" alt="AV-SIM: kịch bản Xe ma, camera thấy ô tô trên biển quảng cáo, LiDAR thấy đường trống" width="420"> |
| Ghép hai cảm biến cho sai số 0,44 m rms, tốt hơn từng cảm biến riêng (0,72 m và 2,28 m) | Camera thấy ô tô in trên biển quảng cáo, LiDAR chỉ thấy đường trống. Cảm biến nào đúng? |

<details>
<summary><b>Lỗi thường gặp</b></summary>

| Triệu chứng | Nguyên nhân | Cách gỡ |
|---|---|---|
| `No such file or directory: requirements.txt` | đang ở thư mục gốc repo | `cd src/av` trước |
| PowerShell chặn `Activate.ps1` | chính sách chạy script của Windows | dùng `.\.venv\Scripts\python.exe` thay cho `python` |
| `pytest: command not found` | chưa kích hoạt venv | `python -m pytest -q` |
| Test TODO báo `NotImplementedError` | chưa làm TODO | bình thường trên starter; `tests/test_reference.py` vẫn phải PASS |
| `ModuleNotFoundError: lidarlab` | chạy từ sai thư mục | chạy lệnh test trong `src/av/` |
| Mặt đường lúc đúng lúc sai giữa các khung | quá ít vòng RANSAC | giữ mặc định 300 vòng (xem "Ghi chú: số vòng RANSAC") |
| Precision rất thấp dù recall cao | nhiều FP `clutter` trên cột, tường, cây | bình thường với pipeline cổ điển; phân tích trong câu 1 |
| `--ground patchwork` in `[skip]` | chưa cài Patchwork++ | cài `pypatchworkpp==1.4.1` hoặc bỏ qua |
| `viewer/realdata.html` không mở được thư mục | trình duyệt không hỗ trợ chọn thư mục | dùng Chrome, Edge hoặc Firefox bản mới |
| `verify.py --rerun` báo không khớp | tệp kết quả cũ hoặc đã bị sửa | Chạy `python run_all.py all`, cập nhật báo cáo rồi chạy `python verify.py --rerun` |

</details>

## Bản đồ thư mục

```text
lidarlab/once.py        TODO 1: đổi trục ONCE → hệ xe
lidarlab/ground.py      TODO 2: RANSAC mặt đường
lidarlab/perception.py  TODO 3–6: DBSCAN, hộp L-shape, IoU hộp xoay, chấm điểm Hungarian
lidarlab/project.py     TODO 7: chiếu điểm LiDAR lên ảnh camera (có default_camera)
lidarlab/fusion.py      TODO 8: iou_2d; hộp camera mô phỏng và hợp nhất muộn
lidarlab/reliability.py bonus C: cờ tin cậy NORMAL / DEGRADED / UNRELIABLE
lidarlab/occupancy.py   bonus D: lưới chiếm dụng BEV
lidarlab/faults.py      lỗi cảm biến: nhiễu, rơi điểm, mất cung, lệch ngoại tham số camera
lidarlab/data.py        chuỗi ONCE tổng hợp; đọc chuỗi thật từ đường dẫn ngoài repo
run_all.py              pipeline · all · select · faults · extrinsic · fusion · latency · reliability · viewer
viewer/realdata.html    xem chuỗi LiDAR trên trình duyệt, đọc file ngay trên máy
tests/                  test_reference.py (13 test có sẵn) · test_todos.py · test_extensions.py (5 test cho phần mở rộng)
verify.py               kiểm bài trước khi nộp
```

## Nguồn

Mã trong `lidarlab/` và trình xem `viewer/` lấy từ AI20K-AV-SIM (tác giả: anh Mậu Dũng), MIT licence, "Copyright (c) 2026 av-sim contributors". Xem [LICENSE](LICENSE) và [NOTICE](NOTICE).

[Góp ý bài lab (30 giây)](https://docs.google.com/forms/d/e/1FAIpQLSd8Mh7YkGEn-hnaePgbli4KqJ8-rkzCrFOIjr3YyCcrDs1UHA/viewform)
