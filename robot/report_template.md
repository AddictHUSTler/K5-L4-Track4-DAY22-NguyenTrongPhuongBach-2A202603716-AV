# Báo cáo Day 22 · Nhánh Robot · Nhận thức 3D

Họ tên: …  ·  MSSV: …  ·  Ngày: …

Số liệu lấy từ `results.json`, `results/*.csv` (và file bonus nếu có). Ghi số với 3–4 chữ số thập phân. Mỗi câu khoảng 80–200 chữ.

## 1. Depth và median scaling

| predictor `noisy` | AbsRel | RMSE (m) | δ1 | scale |
|---|---|---|---|---|
| none | | | | |
| median | | | | |

Sai số 3D sau căn chỉnh: `xyz_median_m` = …, `xyz_p95_m` = … (predictor `noisy`). Robot sai tối đa bao nhiêu mét với 95 % điểm? Vì sao phải nhân median khi chấm, và vì sao số sau median scaling không phải là độ chính xác khi chạy thật?

## 2. Mô hình tương đối và điểm thưa

| predictor `relative` | AbsRel | δ1 |
|---|---|---|
| none | | |
| median | | |
| lsq_depth | | |
| lsq_disparity | | |

Vì sao `lsq_disparity` tốt hơn? Mô hình metric cần căn chỉnh thế nào?

**2b.** Căn chỉnh chỉ bằng điểm LiDAR thưa (`sparse_align`, predictor `relative`):

| căn bằng | % pixel | AbsRel | xyz_p95 (m) |
|---|---|---|---|
| gt_dense | | | |
| sparse, mỗi 6 hàng | | | |
| sparse, mỗi 12 hàng | | | |
| sparse, mỗi 24 hàng | | | |

Mật độ thấp nhất chấp nhận được? Vì sao kết luận có thể không giữ trên dữ liệu thật?

## 3. Ngưỡng mặt đường

| threshold | ground_recall | object_points_lost | low_obstacle_points_lost |
|---|---|---|---|
| 0.1 | | | |
| 0.15 | | | |
| 0.2 | | | |
| 0.3 | | | |

Nhận xét đánh đổi. Ngưỡng nào chấp nhận được cho robot phải tránh vật thấp?

## 4. DBSCAN và box

Số box mỗi khung so với số box nhãn. Khi nào DBSCAN gộp hoặc tách vật? `eps` nên đổi theo khoảng cách thế nào?

## 5. Stereo và ảnh thật

| SGBM (chọn trên seed 0–4) | numDisparities | blockSize | độ phủ | AbsRel | xyz_p95 (m) |
|---|---|---|---|---|---|
| seed 5–9, có kết cấu | | | | | |
| seed 5–9, không kết cấu | | | | | |

| TUM | 1 % | 5 % | 10 % |
|---|---|---|---|
| nearest: RMSE / xyz_p95 | | | |
| linear: RMSE / xyz_p95 | | | |

Vì sao ảnh không kết cấu hỏng? Vì sao RMSE và p95 xếp hạng `nearest`/`linear` ngược nhau, và robot nên tin chỉ số nào?

## 6. Đề xuất và rủi ro

| | threshold | eps | P | R | F1 | low lost |
|---|---|---|---|---|---|---|
| mặc định, seed 5–9 | 0.15 | 0.6 | | | | |
| chọn trên seed 0–4, báo trên seed 5–9 | | | | | | |

Lý do chọn, và một rủi ro khi chuyển sang dữ liệu thật.

## Bonus (nếu làm)

## Dùng AI

Ghi ngắn bạn đã dùng AI vào việc gì (hoặc "không dùng").
