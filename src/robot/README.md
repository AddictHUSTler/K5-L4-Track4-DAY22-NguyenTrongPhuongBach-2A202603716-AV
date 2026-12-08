<p align="center">
  <img src="../../docs/assets/hero.svg" alt="Nhận thức 3D từ pixel đến box · Track 4 · Day 22" width="100%">
</p>

<p align="center">
  <img alt="Nhánh" src="https://img.shields.io/badge/nh%C3%A1nh-Robot-2e548a?style=flat-square">
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-1a3355?style=flat-square">
  <img alt="9 TODO" src="https://img.shields.io/badge/TODO-9-c83538?style=flat-square">
  <img alt="Phần cứng" src="https://img.shields.io/badge/CPU-offline-2f8f5b?style=flat-square">
  <img alt="Track" src="https://img.shields.io/badge/AI20K-Track%204%20%C2%B7%20Day%2022-667085?style=flat-square">
</p>

<h3 align="center">Từ ảnh camera đầu robot đến đám mây điểm,<br><em>từ khung LiDAR đến box có chấm điểm.</em></h3>

# Day 22 · Nhánh Robot · Nhận thức 3D: depth từ camera và LiDAR

**K5 L3L4 · Track 4 · Day 22 · Bài nộp cá nhân.** Giảng viên: anh Tín. Xem [checkpoint](../../CHECKPOINTS.md#robot), [quy tắc làm bài](RULES.md), [hướng dẫn nộp](../../SUBMISSION.md#robot) và [rubric](../../RUBRIC.md#robot).

Bạn sẽ viết các phần cốt lõi của một pipeline nhận thức 3D. Phần camera: chiếu ngược ảnh depth thành đám mây điểm, chiếu điểm về ảnh, chấm một dự đoán depth theo giao thức KITTI. Phần LiDAR: tách mặt đường bằng RANSAC, gom cụm vật thể, tạo box và chấm box trong mặt phẳng nhìn từ trên xuống (BEV). Cuối cùng bạn quét tham số, chọn một thiết lập và viết báo cáo bằng số đo của chính bài.

Sau khi cài thư viện, phần bắt buộc chạy offline trên CPU. Cảnh camera dựng sẵn trong MuJoCo, khung LiDAR có nhãn được sinh theo kiểu KITTI 64 tia, và mẫu TUM đi kèm repo. Thời gian chạy `python run_all.py all` tùy máy.

Repo Day 22 có hai nhánh, bạn chọn một: nhánh robot (thư mục `src/robot/`, tài liệu này) hoặc nhánh xe tự hành (thư mục `src/av/`). Cài đặt, chạy thí nghiệm và test trong `src/robot/`. Tạo `.venv` tại đó. Khi nộp, quay về gốc theo [hướng dẫn nộp](../../SUBMISSION.md#về-thư-mục-gốc).

Mở [hướng dẫn tương tác](../../docs/robot/index.html) trong trình duyệt để xem hình minh họa và sao chép lệnh, kể cả khi offline.

| Robot Unitree G1 trong phòng MuJoCo | Tay Panda và các khối trên bàn |
|---|---|
| <img src="../../docs/assets/sim-g1.png" alt="Robot G1 đứng trong phòng MuJoCo" width="420"> | <img src="../../docs/assets/sim-panda.png" alt="Tay Panda cạnh rổ và các khối màu" width="420"> |

Ảnh chụp từ trình xem của repo mô phỏng robot `track4-sim-resources` (Track 4). Camera trong lab đặt ở độ cao đầu robot G1. Cảnh camera của lab là bản dựng sẵn cùng kiểu, để chạy được ngay không cần tải mô hình robot.

## Lịch 3 giờ

```mermaid
flowchart LR
    S["0:00 Cài đặt<br/>7 test có sẵn PASS"] --> C["0:10 Camera<br/>TODO 1–2"]
    C --> D["0:35 Chấm depth<br/>TODO 3–4, 8"]
    D --> T["1:05 Stereo + TUM thật<br/>TODO 9"]
    T --> L["1:25 LiDAR<br/>TODO 5–7"]
    L --> W["2:05 Quét tham số<br/>chọn seed 0–4, báo 5–9"]
    W --> R["2:30 Báo cáo<br/>verify.py --rerun"]
```

> [!IMPORTANT]
> - Chọn thiết lập trên seed **0–4**, báo số cuối trên seed **5–9**.
> - Mọi số trong báo cáo lấy từ `results.json` / `results/*.csv` do code của bạn sinh ra. Không sửa tay file kết quả, không sửa test hay `verify.py`, không đổi seed hay lưới quét.
> - **Chỉ đọc VinFast từ đường dẫn ngoài repo khi đã được cấp quyền.** Trong báo cáo chỉ ghi số tổng hợp.

## Bước 0 · Cài đặt (10 phút)

### Bash trên macOS hoặc Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python tests/test_todos.py
```

### Windows PowerShell

Clone fork dưới một thư mục ngắn mà bạn có quyền ghi, ví dụ `D:\Labs`. Nếu pip báo `WinError 206` khi cài gói, clone lại vào đường dẫn ngắn rồi tạo `.venv` mới.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python tests/test_todos.py
```

Nếu PowerShell chặn `Activate.ps1`, dùng `.\.venv\Scripts\python.exe` thay cho `python`.

Trên starter, 7 test phần code có sẵn qua và 10 test TODO báo `NotImplementedError`. Đây là kết quả dự kiến trước khi điền TODO.

## Quy ước tọa độ

| Hệ | Trục | Dùng ở |
|---|---|---|
| Camera (OpenCV) | x phải, y xuống, z tới trước | `perc3d/camera.py` |
| LiDAR (KITTI) | x tới trước, y trái, z lên; cảm biến cao 1,73 m | `perc3d/lidar.py`, `perc3d/data.py` |

Box 3D là `[x, y, z, dài, rộng, cao, yaw]` tính bằng mét, `z` là tâm box.

## Bước 1 · Camera: chiếu ngược và chiếu xuôi (30 phút)

File `perc3d/camera.py`. Camera ở độ cao 1,25 m (gần bằng đầu robot G1), nghiêng xuống 8°, FOV dọc 60°. Ảnh depth đo theo trục quang học `z`, pixel không trúng vật là `NaN`.

| TODO | Bạn viết | Test |
|---|---|---|
| 1 `backproject(depth, K)` | pixel `(u, v)` có depth `z` thành điểm `x = (u − cx)·z/fx`, `y = (v − cy)·z/fy`, `z`. Bỏ pixel `NaN` và `≤ 0`. Giữ thứ tự theo hàng | `test_todo1_*` |
| 2 `project_points(points, K, shape)` | điểm `z > 0` thành pixel `u = round(fx·x/z + cx)`. Bỏ điểm ra ngoài ảnh. Hai điểm rơi cùng pixel thì giữ điểm **gần nhất** (z-buffer, gợi ý `np.minimum.at`). Pixel trống là `0` | `test_todo2_*`, `test_todo1_todo2_roundtrip_on_render` |

```bash
python -m pytest -q tests/test_todos.py -k "todo1 or todo2"
```

Test round-trip kiểm sai số lớn nhất khi chiếu ngược rồi chiếu xuôi. Kết quả đúng là `0` hoặc rất gần `0`.

<p align="center">
  <img src="../../docs/assets/robot-depth.png" alt="Ảnh camera MuJoCo, depth thật, depth dự đoán đã căn và đám mây điểm back-project" width="100%">
</p>

Từ trái qua phải: ảnh camera đầu robot, depth thật, depth của Depth Anything V2 Small sau khi căn trong không gian disparity (AbsRel 0,061), và đám mây điểm sau TODO 1. Bước 2 giải thích vì sao phải căn trong disparity.

## Bước 2 · Chấm depth và căn chỉnh tỉ lệ (30 phút)

File `perc3d/metrics.py`.

| TODO | Bạn viết | Test |
|---|---|---|
| 3 `depth_metrics(pred, gt, median_scaling=True)` | giao thức KITTI/monodepth2: chỉ chấm pixel GT hữu hạn trong `(min_depth, max_depth)`; kẹp pred `≥ min_depth`; nếu `median_scaling` thì nhân `scale = median(gt)/median(pred)`; kẹp lại về `[min_depth, max_depth]` **sau** khi nhân. Trả `abs_rel`, `sq_rel`, `rmse`, `delta1..3`, `scale`, `pixels` | `test_todo3_depth_metrics` |
| 4 `fit_scale_shift(pred, gt, space)` | bình phương tối thiểu tìm `s`, `t`. `space='depth'`: `s·pred + t ≈ gt`. `space='disparity'`: `s·pred + t ≈ 1/gt`, rồi trả depth `1/(s·pred + t)` | `test_todo4_fit_scale_shift` |
| 8 `xyz_error(pred, gt, K)` | sai số 3D theo mét trên pixel GT hợp lệ có pred hữu hạn: `|pred − gt| · ‖((u−cx)/fx, (v−cy)/fy, 1)‖` (cùng tia, nên khoảng cách 3D = sai số depth × độ dài tia). Trả `xyz_median_m`, `xyz_p95_m`, `pixels`; `ValueError` nếu sai kích thước hoặc không còn pixel | `test_todo8_xyz_error` |

Sau khi làm TODO 3, 4 và 8, chạy lệnh dưới đây. Lệnh in sai số round-trip và chấm hai predictor giả lập theo bốn cách căn chỉnh (`none`, `median`, `lsq_depth`, `lsq_disparity`).

```bash
python run_all.py depth --seed 0
```

- `noisy`: depth theo mét nhưng sai tỉ lệ (×0,8) và nhiễu 5 %. Giống một mô hình metric bị lệch thang đo.
- `relative`: trả **inverse depth** dạng `a/depth + b` với `a`, `b` không biết trước. Đây là kiểu đầu ra của các mô hình depth tương đối như Depth Anything V2 (bản relative) hay MiDaS.

`AbsRel = mean(|pred − gt| / gt)`. `AbsRel = 0,05` nghĩa là trung bình sai 5 % khoảng cách, tức sai khoảng 10 cm ở vật cách 2 m. `δ1` là tỉ lệ pixel có `max(pred/gt, gt/pred) < 1,25`.

AbsRel là tỉ lệ; robot cần biết sai bao nhiêu **mét**. `xyz_p95_m` trả lời câu đó: 95 % điểm 3D sai ít hơn giá trị này. Đuôi p95 quan trọng hơn median vì va chạm đến từ các điểm sai nhiều nhất (thường ở mép vật).

### Vì sao mô hình tương đối cần căn chỉnh trong không gian disparity

Một ảnh đơn không cho biết thang đo tuyệt đối. Mô hình tương đối được huấn luyện với loss bất biến với tỉ lệ và độ dời **trên inverse depth**. Đầu ra của nó chỉ đúng tới một phép affine `s·d + t` trên disparity. Phép affine đó không phải phép affine trên depth: `1/(s·d + t)` không thể viết thành `α·depth + β`. Vì vậy chỉ nhân median (một tỉ lệ) hoặc khớp `s`, `t` trên depth đều để lại sai số hệ thống. Khớp `s`, `t` trên `1/gt` đưa về đúng mô hình sinh ra dữ liệu.

Mô hình metric (ví dụ Depth Anything V2 Metric) đã cho depth theo mét. Nếu nó chỉ lệch thang đo thì median scaling đủ, và không cần khớp trên disparity. Khi chấm mô hình metric, báo cả hàng `none` vì đó là số dùng được khi không có GT.

### 2b · Khi chạy thật không có GT dày: căn bằng điểm LiDAR thưa

`median` và `lsq_*` ở trên dùng **toàn bộ** GT, điều không có trên robot. `python run_all.py sparse` gọi lại đúng `fit_scale_shift` (TODO 4) nhưng chỉ đưa vào các pixel mà một LiDAR quét thưa chạm tới (`sparse_lidar_like`, mỗi 6/12/24 hàng, mỗi 2 cột ≈ 7,5 / 3,8 / 1,9 % pixel), rồi chấm trên mọi pixel GT. Pixel NaN trong mục tiêu bị bỏ qua, nên không cần TODO mới. Kết quả ghi `results/sparse_sweep.csv`.

Với predictor giả lập, nhiễu độc lập từng pixel nên 2 % pixel đã đủ ước `s`, `t` gần như bằng GT dày. Trên dữ liệu thật, điểm LiDAR dồn ở vài hàng và nhiễu có tương quan, nên mật độ tối thiểu phải đo lại (xem Bước 2d).

## Bước 2c · Stereo SGBM: depth tuyệt đối không cần học (15 phút)

File `perc3d/stereo.py`. Hai camera song song cách nhau baseline `B = 0,12 m`. Một điểm ở độ sâu `z` lệch `d = f·B/z` pixel giữa ảnh trái và phải. `sgbm(left, right, num_disparities, block_size)` đã có sẵn (OpenCV `StereoSGBM`, `P1 = 8·block²`, `P2 = 32·block²`, disparity trả về chia 16, pixel không khớp là NaN).

| TODO | Bạn viết | Test |
|---|---|---|
| 9 `disparity_to_depth(disparity, focal_px, baseline)` | `z = f·B/d`; NaN nếu `d ≤ 0` hoặc không hữu hạn | `test_todo9_disparity_to_depth` |

`camera.render(..., baseline=0.12, texture=True)` render ảnh phải và phủ kết cấu nhiễu cố định theo toạ độ thế giới (depth không đổi). Không có kết cấu, block matching không tìm được điểm tương ứng trên mặt màu phẳng.

```bash
python run_all.py stereo
```

Lệnh quét `numDisparities ∈ {16, 32, 48}` × `blockSize ∈ {3, 5, 7, 9}` trên seed 0–4, chọn cấu hình `xyz_p95_m` nhỏ nhất trong các cấu hình có độ phủ ≥ 0,8, rồi báo trên seed 5–9. Lệnh cũng chạy lại cấu hình đó trên ảnh **không kết cấu** để thấy SGBM hỏng. `numDisparities` là disparity lớn nhất, nên đặt ra **độ sâu gần nhất** đo được: `z_min = f·B/numDisparities`.

## Bước 2d · Ảnh RGB-D thật (TUM): từ depth thưa ra depth dày (5 phút chạy, đọc kết quả)

`tum_sample/` có 8 cặp RGB/depth thật của TUM RGB-D `freiburg1_xyz` (Kinect v1, CC BY 4.0, xem `tum_sample/LICENSE.md`). `perc3d/tum.py` đọc ở nửa độ phân giải (320 × 240), depth PNG 16-bit chia 5000 ra mét, 0 là thiếu.

```bash
python run_all.py tum                    # 1 / 5 / 10 % điểm depth, nội suy nearest và linear
python run_all.py tum --predictor hf     # bonus A: Depth Anything căn bằng chính các điểm thưa đó
```

Chỉ chấm trên pixel hợp lệ **không** được đưa vào làm đầu vào; nếu không, chép lại đầu vào cũng đạt sai số 0. Để ý: `linear` có RMSE thấp hơn nhưng `xyz_p95_m` cao gấp đôi `nearest`, vì nội suy tuyến tính bắc cầu qua mép vật, tạo điểm "bay" giữa tiền cảnh và hậu cảnh.

## Bước 3 · LiDAR: mặt đường, cụm, box (45 phút)

File `perc3d/lidar.py`. `perc3d/data.py` sinh khung LiDAR tổng hợp theo seed: mặt đường hơi dốc và hơi cong, 3–8 ô tô, 1–4 người đi bộ, cột, chướng ngại thấp (cao 0,2–0,35 m) và một bức tường. Chỉ ô tô và người có box nhãn. Cột, tường và chướng ngại thấp không có box, nên box dự đoán trên chúng tính là false positive.

| TODO | Bạn viết | Test |
|---|---|---|
| 5 `ground_plane(points, seed, threshold, iterations, max_tilt)` | RANSAC có seed: mỗi vòng lấy 3 điểm bằng `np.random.default_rng(seed)`, bỏ bộ ba suy biến và mặt phẳng nghiêng quá `max_tilt`, đếm inlier `|n·p + d| ≤ threshold`, giữ mặt phẳng nhiều inlier nhất. Sau đó fit lại bằng SVD trên inlier, chỉ nhận nếu vẫn trong `max_tilt`. Trả `([nx, ny, nz, d], mask)` với `nz > 0` | `test_todo5_ground_plane` |
| 6 `cluster_boxes(points, labels)` | mỗi nhãn DBSCAN (bỏ `-1`) thành một box thẳng trục `[tâm, kích thước, yaw=0]`, theo thứ tự nhãn tăng | `test_todo6_cluster_boxes` |
| 7 `evaluate_boxes(pred, truth, iou_threshold)` | ma trận BEV IoU `(n_truth, n_pred)` bằng `bev_iou`, ghép một-một bằng `match`, rồi tính `tp`, `fp`, `fn`, precision, recall, `mean_iou` | `test_todo7_evaluate_boxes` |

`dbscan`, `bev_iou` (box xoay, cắt đa giác) và `match` (thuật toán Hungary) đã có sẵn. Đọc chúng trước khi viết TODO 7.

```bash
python tests/test_todos.py                                     # cả 17 test PASS
python run_all.py ground --seeds 5 6 7 8 9                     # mặc định threshold 0.15, eps 0.6
python run_all.py ground --seeds 5 --threshold 0.3 --eps 0.4   # thử một thiết lập khác
```

Ngưỡng ghép mặc định là BEV IoU 0,3, không phải 0,5. Box thẳng trục bao quanh một ô tô xoay và chỉ thấy được hình chữ L có IoU thấp hơn box nhãn xoay. Bạn sẽ thấy điều này trong `mean_iou`.

Ngoài precision và recall, khung tổng hợp có nhãn từng điểm nên `run_all.py` đo thêm:

- `ground_recall`: tỉ lệ điểm mặt đường thật được gán là mặt đường.
- `object_points_lost`: tỉ lệ điểm của ô tô và người bị gán nhầm là mặt đường, tức bị xóa trước khi gom cụm.
- `low_obstacle_points_lost`: như trên, cho chướng ngại thấp. Robot hay xe vẫn phải tránh các vật này dù chúng không có box nhãn.

<p align="center">
  <img src="../../docs/assets/robot-lidar.png" alt="Khung LiDAR tổng hợp seed 5 và kết quả tách mặt đường, gom cụm, box" width="100%">
</p>

Seed 5 với `threshold 0.2`, `eps 0.8`: P 0,39, R 0,88, F1 0,54. Recall cao nhưng precision thấp vì cột, tường và chướng ngại thấp cũng thành box (false positive), còn box thẳng trục ôm ô tô xoay có IoU thấp. Thiết lập mặc định (0.15 / 0.6) chỉ đạt F1 0,312 trên seed 5–9, nên Bước 4 mới cần quét tham số. Nhưng F1 cao nhất chưa chắc là lựa chọn tốt: xem thêm `low_obstacle_points_lost`.

## Bước 4 · Quét tham số và chọn thiết lập (25 phút)

```bash
python run_all.py all
```

Lệnh này chạy Bước 1–3 với thiết lập mặc định và quét `threshold ∈ {0.1, 0.15, 0.2, 0.3}` × `eps ∈ {0.4, 0.6, 0.8}` trên seed **0–4** (seed tuning). Kết quả ghi vào `results.json` và `results/sweep.csv` (60 dòng = 12 thiết lập × 5 seed); lệnh cũng chạy `sparse`, `stereo`, `tum` và ghi `results/sparse_sweep.csv`, `results/stereo_sweep.csv`, `results/tum.csv`. `results.json` có cả thiết lập mặc định và thiết lập F1 cao nhất trên seed tuning, đều chấm lại trên seed **5–9** (seed giữ lại).

Chọn thiết lập trên seed 0–4. Báo số cuối trên seed 5–9. Nếu bạn chọn bằng chính các khung dùng để báo cáo, số đo sẽ lạc quan hơn thực tế.

Xem cột `low` (`low_obstacle_points_lost`) cùng F1 trước khi chốt cấu hình. Dùng số đo trên seed 5–9 theo cấu hình bạn chọn.

- **Mặc định:** lấy `ground_default_heldout` trong `results.json`.
- **F1 cao nhất trên seed 0–4:** lấy `ground_tuned_heldout` trong `results.json`.
- **Cặp tham số khác hai cấu hình trên:** thay `threshold` và `eps` trong lệnh dưới đây để sinh `results/ground_choice.json`.

```bash
python run_all.py ground --seeds 5 6 7 8 9 --threshold 0.2 --eps 0.8 --out results/ground_choice.json
```

Ghi cặp tham số và số đo ở câu 6. Chỉ nộp thêm `results/ground_choice.json` nếu dùng cặp tham số khác hai cấu hình có sẵn. Xem [hướng dẫn nộp](../../SUBMISSION.md#robot).

## Bước 5 · Báo cáo (30 phút)

Chép [mẫu Robot](../../report/individual/robot_template.md) vào `report/individual/MSSV_HoTen.md` tính từ gốc repo. Trả lời sáu câu hỏi bằng số trong `results.json` và `results/*.csv` của nhánh Robot. Bạn có thể dùng dấu chấm hoặc dấu phẩy thập phân trong báo cáo.

1. **Depth và median scaling.** So hàng `none` và `median` của predictor `noisy`. Dùng `xyz_after_lsq.xyz_p95_m`: robot sai tối đa bao nhiêu mét với 95 % điểm? Vì sao phải nhân median khi chấm, và vì sao số sau median scaling không phải là độ chính xác khi chạy thật?
2. **Mô hình tương đối và điểm thưa.** So bốn hàng của predictor `relative`; giải thích vì sao `lsq_disparity` tốt hơn hẳn. (2b) Theo `sparse_align`, AbsRel và `xyz_p95_m` đổi thế nào khi chỉ có 7,5 / 3,8 / 1,9 % pixel LiDAR? Vì sao kết luận này có thể không giữ trên dữ liệu thật?
3. **Ngưỡng mặt đường.** Dùng sweep, mô tả cách `threshold` đánh đổi giữa `ground_recall`, `object_points_lost` và `low_obstacle_points_lost`. Ngưỡng nào bạn chấp nhận cho một robot phải tránh vật thấp?
4. **DBSCAN và box.** Vì sao số box mỗi khung lớn hơn nhiều so với số box nhãn? Khi nào DBSCAN gộp hai vật hoặc tách một vật? `eps` nên thay đổi theo khoảng cách thế nào khi mật độ điểm LiDAR giảm theo khoảng cách?
5. **Stereo và ảnh thật.** Cấu hình SGBM chọn trên seed 0–4 và số trên seed 5–9 (AbsRel, độ phủ, `xyz_p95_m`). Vì sao ảnh không kết cấu hỏng? Trên TUM, so `nearest` và `linear` ở 1 / 5 / 10 %: vì sao RMSE và p95 xếp hạng ngược nhau, và robot nên tin chỉ số nào?
6. **Đề xuất và rủi ro.** Ghi thiết lập chọn (`threshold`, `eps`), lý do chọn trên seed 0–4 và số đo trên seed 5–9. Nêu một rủi ro còn lại khi chuyển sang dữ liệu thật (KITTI hoặc VinFast nếu có).

## Bước 6 · Bonus (+10, tùy chọn)

Chọn một trong hai hướng.

**A. Mô hình depth thật trên ảnh MuJoCo và ảnh TUM.** Cần cài thêm (khoảng vài trăm MB) và tải trọng số khoảng 100 MB vào cache Hugging Face ở lần chạy đầu:

```bash
python -m pip install torch transformers
python run_all.py depth --predictor hf --out results/depth_hf.json
python run_all.py depth --predictor hf --metric --model depth-anything/Depth-Anything-V2-Metric-Indoor-Small-hf --out results/depth_hf_metric.json
```

Bản mặc định `Depth-Anything-V2-Small-hf` là mô hình tương đối (chấm trong không gian disparity). Bản `Metric-Indoor` cho depth theo mét và hợp với cảnh trong nhà này hơn bản `Metric-Outdoor`. So hai file với predictor giả lập và giải thích khác biệt. Thêm `python run_all.py tum --predictor hf` (ghi `results/tum_hf.csv`): mô hình được căn scale/shift chỉ bằng 1 / 5 / 10 % điểm depth thật; so với nội suy thuần. Ảnh render là ảnh màu phẳng, không có kết cấu, nên đây không phải đánh giá công bằng cho mô hình.

**B. LiDAR thật.** Chạy `ground` trên ít nhất 20 khung thật và so với khung tổng hợp.

```bash
python run_all.py ground --source kitti --kitti-root /duong/dan/KITTI/object/training --frames 20
python run_all.py ground --source vinfast --vf-root "$VF_ROOT" --vf-labels "$VF_LABELS" --frames 4   # 5 chuỗi × 4 khung
```

KITTI cần đăng ký tài khoản để tải. Bộ VinFast chỉ dành cho người đã được cấp quyền và có điều khoản bảo mật: **không commit file, ảnh, điểm hay nhãn VinFast, kể cả ảnh vẽ từ khung VinFast**. Chỉ đưa số tổng hợp vào báo cáo. Kết quả dữ liệu thật ghi vào `runs/` (đã nằm trong `.gitignore`).

Muốn so với một thuật toán tách mặt đường hiện đại, cài `pypatchworkpp` (Patchwork++) rồi thêm `--ground patchwork`. Patchwork++ dùng tham số riêng nên bỏ qua `--threshold`.

### Mở rộng với robot G1 (không bắt buộc)

Nếu bạn có repo mô phỏng robot `track4-sim-resources` của Track 4, lệnh `python -m labs.leg_g1 depth --seed 0` làm cùng bài depth trên camera đầu của robot Unitree G1. Lệnh đó cần mô hình robot tải từ MuJoCo Menagerie và policy ONNX, nên lab này dùng cảnh dựng sẵn để chạy được ngay.

## Công nghệ mới (12/2026)

Phần này để đọc, không phải cài. Thông tin tổng hợp ngày 06/12/2026. Không có số benchmark nào ở đây được đo lại trong lab.

- **Depth đơn ảnh.** Depth Anything V2 Small (relative, giấy phép Apache-2.0, khoảng 99 MB) và các bản Metric Indoor/Outdoor Small chạy qua `transformers` `pipeline("depth-estimation")` trên CPU. Đây là các mô hình dùng ở Bonus A.
- **Depth Anything 3** (arXiv 2511.10647, gói `depth-anything-3`) cần `xformers` và `numpy<2`. Phù hợp để giảng viên demo, chưa hợp với máy học viên.
- **Giới hạn giấy phép và nền tảng.** MoGe-3 chưa hỗ trợ macOS. UniDepth v2 và VGGT dùng giấy phép CC-BY-NC (không thương mại). Depth Pro có giấy phép chỉ cho nghiên cứu. Đọc giấy phép trước khi dùng trong dự án.
- **Tách mặt đường.** Patchwork++ (`pypatchworkpp`, BSD-2) có wheel cho macOS arm64, Windows và Linux, Python 3.8–3.13. Lab có tùy chọn `--ground patchwork` để so với RANSAC.
- **Detector 3D học sâu.** OpenPCDet cần CUDA và `spconv`. mmdetection3d không còn được bảo trì tích cực từ 2024. Lab không cài các bộ này. Pipeline RANSAC + DBSCAN ở đây là baseline để hiểu vì sao detector học sâu cần thiết: box xoay, tách vật dính nhau và phân loại.

<details>
<summary><b>Lỗi thường gặp</b></summary>

| Triệu chứng | Nguyên nhân | Cách gỡ |
|---|---|---|
| `No such file or directory: requirements.txt` | đang ở thư mục gốc repo | `cd src/robot` trước |
| PowerShell chặn `Activate.ps1` | chính sách chạy script của Windows | dùng `.\.venv\Scripts\python.exe` thay cho `python` |
| Test TODO báo `NotImplementedError` | chưa làm TODO | bình thường trên starter |
| `ModuleNotFoundError: perc3d` | chạy từ sai thư mục | chạy lệnh test trong `src/robot/` |
| Round-trip khác `0` | TODO 2 giữ điểm xa thay vì gần, hoặc làm tròn sai | z-buffer giữ `z` nhỏ nhất, `u = round(fx·x/z + cx)` |
| `lsq_disparity` không tốt hơn `median` | TODO 4 khớp trên depth thay vì `1/gt` | `space='disparity'`: khớp `s·pred + t ≈ 1/gt` rồi trả `1/(s·pred + t)` |
| RANSAC cho kết quả khác test | không dùng đúng `np.random.default_rng(seed)` | tạo rng một lần, rút 3 điểm mỗi vòng |
| `verify.py --rerun` báo không khớp | tệp kết quả cũ hoặc đã bị sửa | Chạy `python run_all.py all`, cập nhật báo cáo rồi chạy `python verify.py --rerun` |
| `--predictor hf` báo thiếu `torch` | chưa cài gói bonus | `python -m pip install torch transformers` |

</details>

## Bản đồ thư mục

```text
perc3d/camera.py     TODO 1–2: back-project, chiếu z-buffer, render cảnh MuJoCo
perc3d/metrics.py    TODO 3–4, 8: chấm depth kiểu KITTI, căn scale/shift, đo sai số XYZ
perc3d/lidar.py      TODO 5–7: RANSAC mặt đường, box từ cụm, chấm box BEV (dbscan, bev_iou, match có sẵn)
perc3d/stereo.py    TODO 9: đổi disparity thành depth để chấm stereo SGBM
perc3d/data.py       sinh khung LiDAR tổng hợp có nhãn theo seed; đọc KITTI / VinFast từ đường dẫn ngoài repo
perc3d/predict.py    predictor giả lập (noisy, relative) và Depth Anything V2 (bonus)
run_all.py           depth · ground · sweep · all
tests/test_todos.py  test của bạn: python tests/test_todos.py
verify.py            kiểm bài trước khi nộp
```

## Ghi công

Cảnh MuJoCo, camera đầu robot G1 và khung LiDAR tổng hợp lấy từ repo mô phỏng robot `track4-sim-resources` của Track 4. Giao thức chấm depth theo KITTI. Mô hình bonus Depth Anything V2 Small (Apache-2.0).

## Nộp bài

Chạy `python verify.py --rerun`, rồi làm theo [hướng dẫn nộp](../../SUBMISSION.md#robot).

[Góp ý bài lab (30 giây)](https://docs.google.com/forms/d/e/1FAIpQLSd8Mh7YkGEn-hnaePgbli4KqJ8-rkzCrFOIjr3YyCcrDs1UHA/viewform)
