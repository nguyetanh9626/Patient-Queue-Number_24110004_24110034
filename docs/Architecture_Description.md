# Mô tả kiến trúc v1

File sơ đồ: [architecture/PatientQueue_Architecture.drawio](../architecture/PatientQueue_Architecture.drawio) (mở bằng draw.io / app.diagrams.net) và bản ảnh [PatientQueue_Architecture.png](../architecture/PatientQueue_Architecture.png).

> Đây là phiên bản **v1** (thiết kế ở Week 1). Khi triển khai ở Week 2–3, nếu có thay đổi nhóm sẽ cập nhật sơ đồ để khớp với hệ thống thật.

## 1. Các thành phần

| Thành phần | Ghi chú trên sơ đồ |
|---|---|
| Bệnh nhân (kiosk / điện thoại) | Lấy số, xem thời gian chờ |
| Nhân viên y tế | Gọi số tiếp theo |
| Màn hình phòng chờ | Hiển thị số đang gọi, nhận dữ liệu qua WebSocket |
| Amazon S3 | Chứa web tĩnh cho 3 loại người dùng |
| API Gateway REST API | `POST /tickets`, `GET /queues/{id}`, `POST /queues/{id}/call-next` |
| API Gateway WebSocket API | `$connect`, `$disconnect`, đẩy số mới xuống màn hình |
| Lambda `TakeNumber`, `GetQueueStatus`, `CallNext`, `WsConnection` | Logic xử lý, chạy bằng **LabRole** |
| DynamoDB `Queues`, `Tickets`, `Connections` | Lưu dữ liệu hàng đợi, phiếu, kết nối |
| Amazon SNS | Gửi SMS/email “sắp đến lượt” |
| IAM LabRole | Role có sẵn của Learner Lab |

Tất cả đặt trong Region **us-east-1**.

## 2. Các luồng dữ liệu (đánh số giống trên sơ đồ)

**① Tải giao diện.** Trình duyệt của bệnh nhân, nhân viên và màn hình tải file HTML/JS từ S3.

**② Lấy số.**
1. Bệnh nhân bấm “Lấy số” → `POST /tickets` với `queueId` (và số điện thoại/email nếu muốn nhận thông báo).
2. Lambda `TakeNumber` gọi `UpdateItem` trên bảng `Queues` với `ADD lastIssued :1` và lấy giá trị mới → đây là số của bệnh nhân.
3. Lambda ghi một item vào `Tickets` với `status = WAITING`.
4. Trả về số thứ tự cho bệnh nhân.

**③ Xem vị trí và thời gian chờ.** `GET /queues/{id}` → Lambda `GetQueueStatus` đọc `Queues` và `Tickets`:
- Số người phía trước = số phiếu còn `WAITING` có số nhỏ hơn số của mình (Query theo `queueId`, điều kiện `ticketNumber < số của mình`).
- Thời gian chờ ước tính = số người phía trước × `avgServiceSeconds`.

**④ Màn hình kết nối WebSocket.** Màn hình mở `wss://...` → route `$connect` → Lambda `WsConnection` lưu `connectionId` vào `Connections`. Khi đóng trang, `$disconnect` xóa item đó.

**⑤ Gọi số.** Nhân viên bấm “Gọi số tiếp theo” → `POST /queues/{id}/call-next` → Lambda `CallNext`:
1. Tìm phiếu `WAITING` nhỏ nhất của hàng đợi, đổi thành `CALLED`, ghi `calledAt`.
2. Cập nhật `currentServing` trong `Queues`, đồng thời cập nhật `avgServiceSeconds` dựa trên thời gian giữa hai lần gọi.

**⑥ Đẩy số mới tới màn hình.** `CallNext` đọc các `connectionId` trong `Connections` và gọi `postToConnection` của WebSocket API cho từng màn hình. Kết nối nào đã chết (lỗi 410 Gone) thì xóa khỏi bảng.

**⑦ Thông báo sắp đến lượt.** `CallNext` lấy phiếu có số = số vừa gọi + 3; nếu phiếu đó có thông tin liên hệ thì publish lên SNS → bệnh nhân nhận SMS/email.

## 3. Các điểm đã cân nhắc

| Khía cạnh | Cách xử lý trong thiết kế |
|---|---|
| **Chi phí** | Toàn bộ là serverless, trả theo lượt dùng. DynamoDB On-Demand. Không có EC2, RDS, NAT Gateway nên không có gì phải “tắt” sau mỗi buổi lab. |
| **Giới hạn Learner Lab** | Dùng `us-east-1`; Lambda dùng LabRole; Lambda ≤ 10 concurrent đủ cho demo. |
| **Tính sẵn sàng** | API Gateway, Lambda, DynamoDB, SNS, S3 đều chạy trên nhiều Availability Zone do AWS quản lý. |
| **Đúng thứ tự số** | Bộ đếm atomic trong DynamoDB tránh trùng số khi nhiều người bấm cùng lúc. |
| **Bảo mật** | S3 bật Block Public Access và mã hóa SSE-S3; DynamoDB mã hóa mặc định; API `call-next` sẽ cần cơ chế bảo vệ (API key hoặc kiểm tra token) – làm ở Week 3. |
| **Thời gian thực** | Dùng WebSocket thay vì polling. |

## 4. Những điểm còn mở (sẽ quyết định ở Week 2–3)

- Cách public trang web trên S3 (S3 static website hay giải pháp khác) vì bucket đang chặn truy cập công khai.
- SNS gửi SMS có bị giới hạn trong Learner Lab không; nếu có thì dùng email.
- Cách bảo vệ API dành cho nhân viên.
- Viết IaC (CloudFormation/SAM) để dựng lại hệ thống.
