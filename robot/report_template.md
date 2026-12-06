# Báo cáo Day 22 · Nhánh Robot · Nhận thức 3D

Họ tên: …  ·  MSSV: …  ·  Ngày: …

Số liệu lấy từ `results.json`, `results/sweep.csv` (và file bonus nếu có). Ghi số với 3–4 chữ số thập phân. Mỗi câu khoảng 80–200 chữ.

## 1. Depth và median scaling

| predictor `noisy` | AbsRel | RMSE (m) | δ1 | scale |
|---|---|---|---|---|
| none | | | | |
| median | | | | |

AbsRel ở 2 m và 7 m nghĩa là gì? Vì sao phải nhân median khi chấm, và vì sao số sau median scaling không phải là độ chính xác khi chạy thật?

## 2. Mô hình tương đối

| predictor `relative` | AbsRel | δ1 |
|---|---|---|
| none | | |
| median | | |
| lsq_depth | | |
| lsq_disparity | | |

Vì sao `lsq_disparity` tốt hơn? Mô hình metric cần căn chỉnh thế nào?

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

## 5. Đề xuất và rủi ro

| | threshold | eps | P | R | F1 | low lost |
|---|---|---|---|---|---|---|
| mặc định, seed 5–9 | 0.15 | 0.6 | | | | |
| chọn trên seed 0–4, báo trên seed 5–9 | | | | | | |

Lý do chọn, và một rủi ro khi chuyển sang dữ liệu thật.

## Bonus (nếu làm)

## Dùng AI

Ghi ngắn bạn đã dùng AI vào việc gì (hoặc "không dùng").
