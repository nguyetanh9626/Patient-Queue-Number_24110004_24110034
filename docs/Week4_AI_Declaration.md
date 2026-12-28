# Khai báo sử dụng AI – Week 4

Công cụ: **Antigravity** (Google DeepMind, dùng model Gemini) trong môi trường lập trình cục bộ.

| Phần công việc | AI hỗ trợ | Công việc do sinh viên thực hiện và kiểm tra |
| :--- | :--- | :--- |
| Khắc phục lỗi dùng lại Gmail trên Amazon SNS (`backend/lambda/create_ticket.py`, `patient-kiosk.js`, `patient-ticket.js`) | Hỗ trợ phân tích nguyên nhân `SUBSCRIBE_FAILED` do SNS từ chối `Subscription already exists with different attributes`; viết hàm `_find_email_subscription()` và `_subscribe_email()` tự gộp `ticketId` vào `FilterPolicy` và cập nhật trạng thái `CONFIRMED` trên giao diện. | Sinh viên trực tiếp chạy giao diện cục bộ, kiểm thử nhận email thật với alias `+1` (`NTQ-046`), kiểm tra lỗi trên email gốc (`NTQ-048`), tự triển khai `create_ticket.py` lên Lambda `pqs-CreateTicket` trên AWS Console và xác minh kết quả. |
| Tính năng Gọi lại phiếu đã bỏ qua ≤ 10 lượt (`backend/lambda/call_next.py`, `get_queue.py`, `staff-dashboard.js`, `dashboard.html`) | Hỗ trợ thiết kế action `recall-skipped` trên `POST /queues/{id}/call-next`, đề xuất trường `maxCalledNumber` để tính đúng số lượt trễ không bị ảnh hưởng khi `currentNumber` tạm lùi, bổ sung nút **Gọi lại** / nhãn **Quá 10 lượt** trên bảng phiếu nhân viên và xử lý cache-busting HTML. | Sinh viên nêu yêu cầu nghiệp vụ (giới hạn 10 lượt), trực tiếp triển khai `call_next.py` và `get_queue.py` lên `pqs-CallNext` và `pqs-GetQueue` trên AWS Console, phát hiện lỗi cache trình duyệt khi kiểm thử trang nhân viên và kiểm tra luồng hoạt động thực tế. |
| Kiểm thử & Tài liệu (`tests/test_lambda_local.py`, `docs/API_Contract.md`, `docs/Week4_Worklog.md`, `docs/Week4_AI_Declaration.md`) | Hỗ trợ viết bổ sung unit test (tổng 17/17 PASS với `moto`), cập nhật hợp đồng API và soạn bản nháp worklog/khai báo AI Week 4. | Sinh viên rà soát lại nội dung tài liệu, đối chiếu số giờ thực tế và kiểm tra trước khi commit lên GitHub. |

## Kiến thức cần nắm khi vấn đáp (Week 4 – phần nâng cấp)

- Vì sao Amazon SNS báo lỗi `different attributes` khi gọi `sns.subscribe()` lặp lại trên cùng 1 địa chỉ email với `FilterPolicy` khác nhau, và cách giải quyết bằng `list_subscriptions_by_topic` + `set_subscription_attributes` (gộp danh sách `ticketId`, giới hạn tối đa 20 mã gần nhất).
- Vì sao cần lưu thêm `maxCalledNumber` song song với `currentNumber` khi triển khai tính năng gọi lại phiếu `SKIPPED`: khi gọi lại phiếu cũ, `currentNumber` tạm lùi về số đó, nếu chỉ lấy `currentNumber - ticketNumber` sẽ tính sai số lượt trễ cho các phiếu `SKIPPED` khác; đồng thời giải thích vì sao lần gọi tiếp theo (`waiting_tickets` lọc `status == WAITING`) vẫn nhảy đúng sang số đang chờ kế tiếp mà không gọi lại các số đã `COMPLETED`/`SKIPPED`.

## Cam kết

Nhóm hiểu và giải thích được mọi phần có AI hỗ trợ. Các bước triển khai, kiểm thử trên AWS Learner Lab (`040942503357`) và xác minh giao diện đều do sinh viên trực tiếp thực hiện.

| Sinh viên | MSSV | Xác nhận |
|---|---|---|
| Phan Minh Nguyệt Anh | 24110004 | ☑ |
| Nguyễn Bảo Ngân | 24110034 | ☑ |
