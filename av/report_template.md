# Báo cáo Day 22 · Nhánh AV · <điền họ tên> · <điền MSSV>

Môi trường: Python <điền>, numpy <điền>, máy <điền CPU>. Lệnh đã chạy: `python run_all.py all`, `python run_all.py select`, <điền lệnh khác nếu có>.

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

## 5. Lỗi cảm biến (và dữ liệu thật nếu làm bonus)

Recall theo loại lỗi (`results.json["faults"]`): <điền>

Lỗi nào làm recall giảm mạnh nhất, vì sao: <điền>

## 6. Đề xuất cấu hình và rủi ro còn lại

- Tiêu chí chọn (chỉ dùng seed 0–2): <điền>
- Cấu hình chọn: easy <điền>, hard <điền>
- Số đo held-out seed 3–4 (P / R / F1 / mean IoU): <điền>
- Một rủi ro còn lại khi đưa lên xe thật: <điền>

## Bonus (nếu có)

<điền: dữ liệu thật (chỉ số tổng hợp) hoặc tiêu chí L-shape mới; nói rõ nếu chọn tham số trên chính các khung hình đem báo cáo>

## Ghi nhận hỗ trợ

<điền theo thông báo của Key Coach về dùng AI>
