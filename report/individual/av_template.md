# Báo cáo Day 22 · Nhánh AV · <điền họ tên> · <điền MSSV>

Môi trường: Python <điền>, numpy <điền>, máy <điền CPU>. Lệnh đã chạy: `python run_all.py all`, `python run_all.py select`. Nếu chạy lệnh khác, ghi thêm ở đây.

Giữ tám tiêu đề đánh số từ 1 đến 8 khi điền mẫu báo cáo.

## 1. Giai đoạn gây nhiều lỗi nhất

Bảng FN theo giai đoạn và FP theo loại, seed 0–4 (từ `results.json["failures"]`):

| Mức | FN ground | FN cluster | FN size_filter | FN box_or_merge | FP near_object | FP clutter |
|---|---|---|---|---|---|---|
| easy | <điền> | <điền> | <điền> | <điền> | <điền> | <điền> |
| hard | <điền> | <điền> | <điền> | <điền> | <điền> | <điền> |

Nhận xét (vì sao precision thấp dù recall cao): <điền>

## 2. Ngưỡng mặt đường và khoảng cách gom cụm

Dẫn ít nhất 3 dòng từ `results/sweep.csv` hoặc `results.json["sweep"]["mean_over_seeds"]`: <điền>

Tham số nào quan trọng hơn, và khoảng cách gom cụm nhỏ / lớn gây lỗi gì: <điền>

## 3. Grid và DBSCAN

| Thuật toán | Khoảng cách (m) | P | R | mean IoU | ms/frame |
|---|---|---|---|---|---|
| grid | <điền> | <điền> | <điền> | <điền> | <điền> |
| dbscan | <điền> | <điền> | <điền> | <điền> | <điền> |

Nhận xét: <điền>

## 4. L-shape và hộp thẳng trục (AABB)

| Mức | mean IoU L-shape | mean IoU AABB |
|---|---|---|
| easy | <điền> | <điền> |
| hard | <điền> | <điền> |

Khi nào L-shape không giúp: <điền>

## 5. Lỗi cảm biến

Recall theo loại lỗi trên dữ liệu tổng hợp (`results.json["faults"]`): <điền>

Lỗi nào làm recall giảm mạnh nhất, vì sao: <điền>

Nếu làm bonus với dữ liệu thật, thêm phần so sánh ở đây.

Q5b (chỉ trả lời nếu làm Bonus C). Ghi ngưỡng chọn trên seed 0–2, tỉ lệ gắn cờ theo từng lỗi trên seed 3–4 và tỉ lệ báo động giả trên dữ liệu sạch. Lấy số từ `results.json["reliability"]`.

## 6. Đề xuất cấu hình và rủi ro còn lại

- Tiêu chí chọn (chỉ dùng seed 0–2): <điền>
- Cấu hình chọn: easy <điền>, hard <điền>
- Số đo held-out seed 3–4 (P / R / F1 / mean IoU): <điền>
- Một rủi ro còn lại khi đưa lên xe thật: <điền>

## 7. Lệch ngoại tham số camera

Tính độ lệch khi yaw 2° ở khoảng cách 30 m. Đối chiếu hai cấu hình easy (0,1 m, 2°) và (0,2 m, 5°) trong `results/extrinsic.csv`. Với mỗi cấu hình, ghi lệch pixel trung vị, IoU 2D, recall và precision sau hợp nhất.

- Kết quả tính tay (m): <điền kết quả bằng số>
- Số đo thực nghiệm: <điền các số lấy từ CSV>

Vì sao tịnh tiến 0,1–0,2 m ít hại hơn quay 2–5°: <điền>

## 8. Hợp nhất camera và LiDAR

Từ `results/fusion.csv` (phạm vi trong tầm nhìn camera): precision trước/sau <điền>, recall trước/sau <điền>. Camera ở đây là camera giả lập từ nhãn thật (lạc quan): <điền nhận xét về điều này>

Độ trễ (`results.json["latency"]`, p50 / p95 ms, grid và DBSCAN): <điền>

## Bonus (nếu làm)

Nếu làm bonus, ghi lựa chọn A, B, C hoặc D và dẫn số đo. Với dữ liệu thật, chỉ ghi số tổng hợp và nói rõ nếu chọn tham số trên chính các khung đem báo cáo.

## Ghi nhận hỗ trợ

<điền theo thông báo của Key Coach về dùng AI>
