# Báo cáo Day 22 · Nhánh AV · Nguyễn Trọng Phương Bách · 2A202603716

Môi trường: Python 3.12.3, numpy 2.5.5, máy Intel Core i7-12650H. Lệnh đã chạy: `python run_all.py all`, `python run_all.py select`, `python run_all.py reliability` (Bonus C).

## 1. Giai đoạn gây nhiều lỗi nhất

Bảng FN theo giai đoạn và FP theo loại, seed 0–4 (từ `results.json["failures"]`):

| Mức | FN ground | FN cluster | FN size_filter | FN box_or_merge | FP near_object | FP clutter |
|---|---|---|---|---|---|---|
| easy | 0 | 2 | 0 | 40 | 105 | 2710 |
| hard | 0 | 4 | 20 | 125 | 215 | 4351 |

Nhận xét (vì sao precision thấp dù recall cao): FN chủ yếu nằm ở `box_or_merge` (40/42 ở easy, 125/149 ở hard). Cụm có hộp nhưng tâm lệch quá 2 m, hoặc hai vật bị gộp làm một. Mặt đường không làm mất vật nào (FN ground = 0). FP gần như toàn bộ là `clutter` (2710/2815, khoảng 96% ở easy; 4351/4566, khoảng 95% ở hard). Cột, tường, cây không có nhãn nhưng cao hơn 0,8 m nên lọt qua bộ lọc kích thước, và pipeline coi chúng là vật. Vì vậy seed 0 easy có recall 0,875 nhưng precision chỉ 0,071 (TP 42, FP 550). Pipeline không có bước phân loại nên không loại được các hộp này.

## 2. Ngưỡng mặt đường và khoảng cách gom cụm

Dẫn từ `results.json["sweep"]["mean_over_seeds"]`, easy, grid, ngưỡng mặt đường 0,15 m (P / R / mean IoU):

- ô 0,2 m: 0,0462 / 0,8748 / 0,4130
- ô 0,3 m: 0,0691 / 0,8303 / 0,6281
- ô 0,5 m: 0,0850 / 0,7604 / 0,8253
- giữ ô 0,3 m, đổi ngưỡng mặt đường 0,08 / 0,15 / 0,30 m: recall 0,8303 ở cả ba, mean IoU 0,6284 / 0,6281 / 0,6270

Tham số nào quan trọng hơn, và khoảng cách gom cụm nhỏ / lớn gây lỗi gì: khoảng cách gom cụm quan trọng hơn hẳn. Ngưỡng mặt đường chỉ là ngưỡng inlier của RANSAC. Mặt đường tổng hợp phẳng nên cả ba ngưỡng cho gần cùng một mặt phẳng, và điểm vật vẫn được tách bằng `h_min` = 0,25 m. Khoảng cách nhỏ (0,2 m) tách một xe thành nhiều mảnh: nhiều FP `near_object`, hộp chỉ phủ một phần xe nên mean IoU thấp (0,41), còn recall cao vì gần như luôn có một mảnh nằm gần tâm. Khoảng cách lớn (0,5 m) gộp xe với vật bên cạnh: thêm FN `box_or_merge`, recall giảm còn 0,76 ở easy và 0,57 ở hard, nhưng hộp nào khớp thì khớp tốt hơn (mean IoU 0,83).

## 3. Grid và DBSCAN

Easy, ngưỡng mặt đường 0,15 m, trung bình seed 0–4. Grid 0,3 m và DBSCAN eps 0,5 m là hai cấu hình có recall gần nhau nhất:

| Thuật toán | Khoảng cách (m) | P | R | mean IoU | ms/frame |
|---|---|---|---|---|---|
| grid | 0,3 | 0,0691 | 0,8303 | 0,6281 | 17,33 |
| dbscan | 0,5 | 0,0751 | 0,8229 | 0,6737 | 52,46 |

Nhận xét: chất lượng gần nhau. DBSCAN cho mean IoU cao hơn khoảng 0,05 vì biên cụm đi theo khoảng cách giữa các điểm chứ không theo ô lưới. Grid nhanh gấp khoảng 3 lần: grid chỉ nối các ô đã chiếm bằng union-find, còn DBSCAN phải tìm láng giềng cho từng điểm và duyệt BFS bằng vòng lặp Python. Ở hard cũng vậy (grid 0,3 m: 25,43 ms, DBSCAN 0,5 m: 70,05 ms). Nếu cần chạy thời gian thực trên CPU thì chọn grid.

## 4. L-shape và hộp thẳng trục (AABB)

| Mức | mean IoU L-shape | mean IoU AABB |
|---|---|---|
| easy | 0,6295 | 0,6075 |
| hard | 0,4838 | 0,4839 |

Khi nào L-shape không giúp: L-shape chỉ hơn AABB 0,022 ở easy và bằng AABB ở hard. Phần lớn xe trong cảnh chạy dọc trục x của xe ego, nên hộp thẳng trục đã gần đúng hướng. L-shape cần thấy rõ hai cạnh vuông góc. Ở hard có nhiễu 6 cm và cụm hay bị tách hoặc gộp, nên góc tìm được không ổn định và lỗi chính nằm ở cụm sai chứ không ở hướng hộp. L-shape cũng không giúp khi vật ở xa chỉ còn vài điểm trên một cạnh, hoặc khi vật không có dạng hộp (người, cột).

## 5. Lỗi cảm biến

Recall theo loại lỗi trên dữ liệu tổng hợp (`results.json["faults"]`), toàn bộ seed, cùng tập nhãn: không lỗi 0,8333; nhiễu 5 / 10 / 20 cm: 0,8214 / 0,7976 / 0,6230; rơi 25 / 50 / 75% điểm: 0,8294 / 0,7381 / 0,4246; mất cung 90°: 0,6071.

Lỗi nào làm recall giảm mạnh nhất, vì sao: rơi 75% điểm làm recall giảm mạnh nhất (giảm 0,4087, TP từ 210 còn 107). Vật ở xa vốn đã thưa. Mất 3/4 số điểm thì cụm còn dưới `min_pts` = 8, hoặc hộp quá nhỏ, quá thấp và bị bộ lọc kích thước loại. Rơi 25% gần như vô hại (giảm 0,004) vì cụm vẫn đủ điểm, nên tác động không tuyến tính theo mức rơi. Mất cung 90° giảm 0,2262, gần đúng với 1/4 tầm nhìn bị mất. Nhiễu 20 cm giảm 0,2103 và kéo mean IoU từ 0,6295 xuống 0,3581 vì cụm bị nhòe và tách sai.

Q5b (Bonus C). Ngưỡng chọn trên seed 0–2 (`results.json["reliability"]["thresholds"]`, degraded / unreliable): giữ điểm 0,751 / 0,600; tỉ lệ inlier mặt đường 0,282 / 0,231; tỉ lệ khớp camera 0,558 / 0,558. Tỉ lệ khung bị gắn cờ (DEGRADED hoặc UNRELIABLE) trên seed 3–4, 12 khung mỗi dòng: nhiễu 5 / 10 / 20 cm: 0,17 / 0,42 / 1,00; rơi 25 / 50 / 75%: 0,50 / 1,00 / 1,00; mất cung 90°: 0,58; lệch ngoại tham số (0,1 m, 2°): 0,58; (0,2 m, 5°): 0,92. Báo động giả trên dữ liệu sạch: 0,17 chung, 0,167 ở easy và 0,25 ở hard, trong khi trên seed 0–2 là 0,00. Cờ bắt chắc các lỗi nặng (nhiễu 20 cm, rơi từ 50%) vì giữ điểm và tỉ lệ inlier tụt rõ. Lỗi nhẹ chỉ bắt được một phần vì tín hiệu gần với khung sạch. Lệch ngoại tham số chỉ thấy qua tỉ lệ khớp camera vì tín hiệu LiDAR không đổi. Báo động giả tăng từ 0 lên 0,17 khi sang seed mới cho thấy ngưỡng chọn trên 3 seed hơi sát với dữ liệu dev, nên cần nhiều khung sạch hơn khi chọn ngưỡng.

## 6. Đề xuất cấu hình và rủi ro còn lại

- Tiêu chí chọn (chỉ dùng seed 0–2): F1 cao nhất trên seed 0–2, F1 tính từ precision và recall trung bình (`python run_all.py select`). Không dùng số đo seed 3–4 để chọn.
- Cấu hình chọn: easy DBSCAN eps 0,8 m, ngưỡng mặt đường 0,15 m; hard grid ô 0,5 m, ngưỡng mặt đường 0,30 m
- Số đo held-out seed 3–4 (P / R / F1 / mean IoU): easy 0,0941 / 0,8154 / 0,1687 / 0,8220; hard 0,0713 / 0,5000 / 0,1247 / 0,6813
- Một rủi ro còn lại khi đưa lên xe thật: precision dưới 0,1, tức khoảng 10 hộp giả cho mỗi hộp đúng, chủ yếu từ cột, tường, cây. Nếu đưa thẳng vào planner, xe sẽ phanh vô cớ. Ngoài ra F1 bị precision kéo xuống nên tiêu chí này ưu tiên khoảng cách gom cụm lớn và chấp nhận recall 0,50 ở hard, tức một nửa số xe bị bỏ sót. Trên xe thật cần thêm bộ lọc theo lớp (camera hoặc mô hình học) và chọn lại theo tiêu chí ưu tiên recall.

## 7. Lệch ngoại tham số camera

Tính độ lệch khi yaw 2° ở khoảng cách 30 m. Đối chiếu hai cấu hình easy (0,1 m, 2°) và (0,2 m, 5°) trong `results/extrinsic.csv`. Với mỗi cấu hình, ghi lệch pixel trung vị, IoU 2D, recall và precision sau hợp nhất.

- Kết quả tính tay (m): 1,05 (30 · tan 2° = 30 · 0,0349 = 1,05 m; tương tự yaw 5° ở 30 m: 30 · tan 5° = 2,62 m)
- Số đo thực nghiệm: easy (0,1 m, 2°): lệch trung vị 39,87 px, IoU 2D 0,439, recall 0,528, precision 0,783; easy (0,2 m, 5°): lệch trung vị 97,08 px, IoU 2D 0,165, recall 0,268, precision 0,418. Không lệch: recall 0,780, precision 0,923.

Vì sao tịnh tiến 0,1–0,2 m ít hại hơn quay 2–5°: lệch pixel do quay bằng khoảng f · tan(θ), không phụ thuộc khoảng cách. Chỉ quay 2° đã lệch 34,99 px, quay 5° lệch 87,47 px, ở gần và ở xa như nhau. Lệch pixel do tịnh tiến bằng khoảng f · dt / Z, giảm theo khoảng cách: dt 0,1 m chỉ lệch 4,84 px trung vị (6,83 px dưới 20 m, 3,14 px từ 20 m trở lên), IoU 2D vẫn 0,910 và recall sau hợp nhất không đổi (0,780). Trên mặt đất, quay 2° tương đương lệch 1,05 m ở 30 m, lớn gấp 5–10 lần lỗi tịnh tiến, nên hộp camera và hộp LiDAR không còn khớp ở ngưỡng IoU 0,3 và bước hợp nhất bỏ nhầm hộp đúng.

## 8. Hợp nhất camera và LiDAR

Từ `results/fusion.csv` (phạm vi trong tầm nhìn camera): precision trước/sau easy 0,087 / 0,923, hard 0,096 / 0,917; recall trước/sau easy 0,846 / 0,780, hard 0,743 / 0,609. Camera ở đây là camera giả lập từ nhãn thật (lạc quan): hộp camera sinh từ nhãn cộng nhiễu pixel và tỉ lệ bỏ sót, không có phát hiện sai. Vì vậy mọi hộp LiDAR trên cột, tường đều bị loại và precision tăng gần 10 lần. Camera thật có FP riêng nên mức tăng sẽ thấp hơn. Recall giảm vì camera bỏ sót một phần xe (tỉ lệ khớp camera 0,867 ở easy, 0,712 ở hard), và hộp LiDAR không được camera xác nhận thì bị bỏ. Trên toàn cảnh, kể cả ngoài tầm nhìn camera, precision chỉ tăng từ 0,069 lên 0,104 ở easy vì hộp ngoài tầm nhìn được giữ nguyên.

Độ trễ (`results.json["latency"]`, p50 / p95 ms, 30 khung mỗi dòng): easy grid 25,66 / 27,96, easy DBSCAN 63,58 / 92,72; hard grid 33,89 / 36,93, hard DBSCAN 79,59 / 91,67. Grid gần với số mẫu trong README (16–21 ms), DBSCAN chậm hơn mẫu (40–52 ms) vì phần BFS viết bằng vòng lặp Python. DBSCAN chậm hơn grid khoảng 2,3–2,5 lần ở p50. p95 của DBSCAN easy cao hơn hẳn p50 vì vài khung có nhiều điểm vật hơn.

## Bonus (nếu làm)

Bonus C: cờ tin cậy. Cài `reliability_flag` trong `lidarlab/reliability.py`: bỏ qua tín hiệu thiếu hoặc `None`; có tín hiệu nào dưới ngưỡng `unreliable` thì trả UNRELIABLE, nếu không thì có tín hiệu nào dưới ngưỡng `degraded` thì trả DEGRADED, còn lại NORMAL. Ngưỡng do `python run_all.py reliability` chọn trên seed 0–2, số báo trên seed 3–4 nằm ở Q5b và `results/reliability.csv`. Không dùng thêm seed ngẫu nhiên nào ngoài seed của lab.

## Ghi nhận hỗ trợ

Dùng Claude Code để viết nháp mã TODO 1–8 và Bonus C, chạy test và thí nghiệm, soạn nháp báo cáo. Tôi đọc lại các hàm, đối chiếu với docstring và số mẫu trong README, và kiểm tra các số trong báo cáo với `results.json` và `results/*.csv`.
