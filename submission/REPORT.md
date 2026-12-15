# Báo cáo và phiếu phát hành v2 · Lab Day 28 (Buổi 13)

- **MSHV:** 2A202603556
- **Họ và tên:** Nguyen Quoc Viet
- **Lớp:** L3–L4

## 1. Dự đoán trước khi chạy pipeline

| # | Dự đoán |
|---|---|
| 1 | Tỷ lệ rớt khung không bằng 0: độ trễ trung bình thấp hơn 33,3 ms vẫn có thể che khuất các khung riêng lẻ quá hạn. |
| 2 | `EgoMLP` có L2 vòng hở thấp nhờ shortcut lịch sử tốc độ nhưng sẽ xếp hạng thấp hơn khi tự điều khiển vòng kín. |
| 3 | Phát lại cứng có thể quy va chạm đuôi cho planner phanh sớm; tác nhân phía sau phản ứng sẽ loại bỏ phần lớn va chạm giả. |
| 4 | Không đủ kết luận xác suất va chạm dưới 1% với 0/30 lượt; cận trên Wilson một phía xấp xỉ 9,5%. |
| 5 | Dự đoán `PercMLP_plus` có L2 vòng hở cao hơn `PercMLP` dù an toàn vòng kín tốt hơn. |

## 2. Phát lại nhật ký và kiểm toán lát cắt

- Thẻ kê khai thiếu `model_sha256`; thiếu hash mô hình làm mất khả năng truy nguyên chính xác artefact của lần chạy.
- Độ trễ trung bình `det-v2` là **26,607 ms**, nhưng tỷ lệ rớt khung thời gian thực là **13,33%** do phải xét từng khung vượt 33,3 ms.
- `day_occluded` giảm **5,8 điểm phần trăm** (delta −0,058); `night_rain` tăng 41,6 điểm phần trăm.

## 3. Vòng hở so với vòng kín

- Hạng nhất vòng hở: `EgoMLP`, ADE **0,033098 m**. Hạng nhất vòng kín: `PercMLP_plus`, điểm **0,957667**.
- Tương quan hạng Spearman là **−0,60**. `EgoMLP` tận dụng lịch sử vận tốc để khớp log nhưng không nhìn vật cản. `PercMLP` gặp lệch phân phối trạng thái khi hành động của nó làm trạng thái tương lai khác log huấn luyện. Dữ liệu vòng kín DAgger cải thiện lựa chọn planner: `PercMLP_plus` dẫn đầu vòng kín dù ADE vòng hở là 0,552244 m.

## 4. Kịch bản và tác nhân phản ứng

- Chuyển từ `replay` sang `reactive` loại **60/60 va chạm đuôi giả** (60 xuống 0).
- Log tự nhiên phủ **9/20 ô**, tỷ lệ **0,45**; còn 11 ô trống cần thu thập hoặc mô phỏng thêm.
- Lưới cắt ngang: tỷ lệ ô va chạm `PercMLP` **100%**, `PercMLP_plus` **0%**.

## 5. Thống kê và quyết định phát hành

- Trên 60 kịch bản ghép cặp: Wilson 95% của `v1` **[0,738852; 0,919027]**, `v2_monolith` **[0,057676; 0,221790]**, `v2_staged_patch` **[0,911447; 0,997052]**. Scene-Cluster Bootstrap của `v2_staged_patch`: **[0,95; 1,00]**. Có **10** cặp bất đồng (1 trường hợp v1-only, 9 trường hợp v2-only).
- Cận trên xác suất va chạm khi 0/30 lượt lỗi là **0,095034** (9,50%), không phải 0%.
- Oracle Substitution xác định nút thắt trên dữ liệu này là **planner**, với mức tăng **+0,833333**; tiếp theo là độ trễ +0,083333, nhận thức +0.
- Lá chắn an toàn: `shield_ttc_s` **1,1 s**, `shield_brake` **1,6 m/s²**. Tập held-out đạt tỷ lệ va chạm **0%**, điểm vòng kín trung bình **0,983333**.
- Quyết định cổng 6 quy tắc:
  - `v2_monolith`: **ROLLBACK**, trượt R2–R6.
  - `v2_dagger_only`: **HOLD**, trượt R2 và R3.
  - `v2_staged_patch`: **PROMOTE**, đạt cả sáu quy tắc.
  - Phương án chọn: **`v2_staged_patch` (`PROMOTE`)**.
- Đường cong thành công ở 0/100/200 ms: v1 **0,85/0,85/0,85**; v2 chưa vá **0,95/0,95/0,95**; v2 đã vá **0,983333/0,983333/0,983333**. Đường cong phẳng trong mô phỏng vì planner còn biên an toàn; R6 là một kịch bản stress cụ thể, không chứng minh khả năng chịu mọi độ trễ hoặc mọi phân phối ngoài mẫu.
- Bốn lỗi cài sẵn: B1 đếm tỷ lệ từng khung vượt ngân sách, tránh bỏ sót đuôi trễ; B2 đặt điểm va chạm bằng 0, tránh thưởng cho lượt nguy hiểm; B3 dùng cận nhị thức chính xác, tránh kết luận xác suất lỗi bằng 0; B4 tính mức giảm `success_0ms - success_200ms`, để suy giảm mang dấu dương.

## 6. Đối chiếu dự đoán và kế hoạch tiếp theo

- Dự đoán 1–4 đúng theo số đo. Dự đoán 5 không được xem là dữ kiện chung: kết quả cần đối chiếu L2 thực tế từng planner; ở bộ này `PercMLP_plus` có ADE 0,552244 m, thấp hơn `PercMLP` 0,848995 m, nên dự đoán tăng đã sai.
- Phát lại cứng không cập nhật hành vi xe sau khi robot phanh, do đó gán nhầm va chạm đuôi cho robot; tác nhân phản ứng giảm 60 va chạm đuôi xuống 0. `PercMLP` có giới hạn lực phanh, góp phần gây lỗi ở các tình huống cắt ngang sát; lá chắn phải cân bằng tránh va chạm và duy trì tiến độ.
- 90 đoạn log chỉ phủ 45% miền chia ô vì dữ liệu tự nhiên tập trung ở một số mức khoảng hở/tốc độ; số cặp bất đồng xác định đúng các tình huống cần mở log và phân tích nguyên nhân thay vì chỉ so tỷ lệ tổng.
- Trước phát hành tiếp theo, thu thêm dữ liệu `day_occluded` và các ô miền vận hành còn trống; chạy bản ứng viên ở shadow mode trên cùng tuyến và cùng thời điểm, so khớp log/độ trễ/lát cắt/vòng kín trước khi cho điều khiển. Chỉ lo ngại độ trễ truyền lệnh khi đo thực tế cho thấy nó vượt biên an toàn của planner hoặc làm xấu kết quả stress; đường cong mô phỏng 200 ms hiện đang phẳng.

## 7. Kiểm tra và thử thách mở

- `pytest`: **26/26 đạt**.
- `evaluate.py`: **70,00/70,00 điểm máy chấm công khai**, gồm **15/15** điểm thử thách `safe_policy_action` trên P1/P2.
- Bộ P1/P2 là fixture công khai; kết quả không thay thế kiểm định trên gói Release Pack ẩn E1–E5.
