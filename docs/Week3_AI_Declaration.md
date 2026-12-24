# Khai báo sử dụng AI – Week 3

Công cụ: **Antigravity** (Google DeepMind, dùng model Gemini & Claude) trong môi trường lập trình cục bộ.

| Phần công việc | AI hỗ trợ | Công việc do sinh viên thực hiện và kiểm tra |
| :--- | :--- | :--- |
| Bảo mật & Phân quyền (`backend/lambda/staff_auth.py`, `create_ticket.py`, `get_ticket.py`) | Hỗ trợ so sánh Cognito với API Gateway Lambda Authorizer; viết bản nháp `pqs-StaffAuthorizer` (Bearer token HMAC-SHA256), endpoint `POST /staff/login` và mã xác minh 6 ký tự (`accessCode`) khi tra cứu phiếu. | Sinh viên lựa chọn phương án phù hợp giới hạn AWS Learner Lab, kiểm tra luồng chặn `401`/`403` tại API Gateway, kiểm tra tương thích ngược cho phiếu cũ Week 2 và trực tiếp kiểm thử đăng nhập/đăng xuất nhân viên. |
| Hoàn thiện Backend & SNS (`backend/lambda/call_next.py`, `get_queue.py`, `common.py`) | Hỗ trợ bổ sung API `GET /queues/{id}/tickets`, thao tác `recall`/`finish`/`PATCH isOpen`, sửa lỗi kiểu `action`, gỡ `notifiedAt` khi SNS lỗi, tích hợp SNS Email Filter Policy & SNS SMS (`test`/`live`), thêm log JSON và metric EMF. | Sinh viên chạy kiểm tra thực tế trên CloudShell phát hiện tài khoản Learner Lab chặn `PinpointSmsVoiceV2` (`AuthorizationError`), xác nhận không giả lập gửi SMS thành công; trực tiếp test gửi Email SNS Filter Policy về 2 hộp thư riêng (`NTQ-028`, `NHI-012`) và đối chiếu dữ liệu trong DynamoDB. |
| CloudWatch & IaC (`backend/template.yaml`, `aws/deployment-scripts/deploy.sh`) | Hỗ trợ khai báo 4 CloudWatch Alarm (đủ tag `Project`/`Owner`), Dashboard `pqs-dashboard`, tham số `AllowedOrigin`, `SmsMode`, `StaffPassword` (`NoEcho`) và lệnh đặt log retention 14 ngày. | Sinh viên tự chạy `deploy.sh` trên AWS CloudShell (tài khoản `040942503357`, `us-east-1`), xác minh cập nhật stack không mất dữ liệu trong `pqs-Queues`/`pqs-Tickets`, kiểm tra 4 Alarm trạng thái `OK` và biểu đồ thực tế trên CloudWatch Dashboard. |
| Giao diện (`frontend/`) | Hỗ trợ cập nhật trang chủ (chỉ giữ lấy số & màn hình chờ), form đăng nhập nhân viên, mở khóa 3 nút gọi lại / hoàn thành riêng / tạm dừng, ô nhập Email/SĐT VN, mã xác minh tra cứu phiếu và WebSocket exponential backoff. | Sinh viên trực tiếp mở giao diện cục bộ (`localhost:8080`) kết nối API thật trên AWS, phát hiện lỗi UI gọi API trước khi nhập mã và lỗi `Failed to fetch` khi chưa deploy `PATCH`, sau đó kiểm thử lại toàn bộ luồng trên trình duyệt. |
| Kiểm thử & Tài liệu (`tests/`, `docs/`) | Hỗ trợ mở rộng 16 unit test cục bộ (`moto`), cập nhật `run-aws-tests.sh` và soạn bản nháp báo cáo Week 3, test report, hướng dẫn triển khai và worklog. | Sinh viên trực tiếp chạy kiểm thử trên AWS CloudShell (`deploy_output_w3_*.txt`, `test_output_w3_*.txt`), chụp ảnh minh chứng AWS Console/WebSocket/SNS vào 8 thư mục `evidence/Week3/`, rà soát nội dung tài liệu và tự kiểm tra số giờ làm việc. |

Sinh viên tự thực hiện: đăng nhập AWS Academy Learner Lab, chạy triển khai và kiểm thử trên CloudShell, kiểm tra quyền `PinpointSmsVoiceV2` của SNS SMS, xác nhận email SNS trên 2 hộp thư khác nhau, chạy thử giao diện nhân viên/người bệnh/màn hình TV, chụp toàn bộ ảnh minh chứng có Account ID/Region/thời gian, kiểm tra và đẩy commit theo tiến độ trên GitHub.

## Kiến thức cần nắm khi vấn đáp (Week 3)

- Vì sao chọn **API Gateway Lambda Token Authorizer** (`pqs-StaffAuthorizer`) thay vì Amazon Cognito trên AWS Learner Lab; khác biệt giữa ẩn nút trên Frontend và bảo vệ tại API Gateway.
- Cơ chế cấp & xác minh Bearer token HMAC-SHA256 (`POST /staff/login`, hạn `exp`, lưu tạm `sessionStorage`, không lưu mật khẩu trong Git).
- Vì sao cần mã xác minh 6 ký tự (`accessCode`) khi tra cứu phiếu và cách giữ tương thích ngược với phiếu cũ Week 2.
- Vì sao đổi từ 40 request `GET /tickets/{id}` sang 1 request `GET /queues/{id}/tickets` (tránh throttling 10 Lambda đồng thời của Learner Lab).
- Cách hoạt động của **Amazon SNS Filter Policy** theo `MessageAttributes.ticketId` để gửi email riêng cho từng phiếu mà không gửi nhầm người khác; vì sao AWS SNS bắt buộc bấm `Confirm subscription`.
- Lý do không gửi được SNS SMS thật về Việt Nam (`+84`) trên Learner Lab (`PinpointSmsVoiceV2` `AuthorizationError`, Sandbox, chi phí, Brandname VN) và cách hệ thống ghi nhận trung thực (`TEST_MODE_NOT_SENT` / `FAILED`), không giả lập thành công.
- Cách hoạt động của log JSON cấu trúc, CloudWatch Embedded Metric Format (EMF), 4 CloudWatch Alarm, Dashboard `pqs-dashboard` và đặt log retention 14 ngày để tiết kiệm chi phí.

## Cam kết

Nhóm hiểu và giải thích được mọi phần có AI hỗ trợ. Tài nguyên AWS, kết quả kiểm thử và minh chứng đều do sinh viên tự thực hiện trên tài khoản Learner Lab `040942503357`.

| Sinh viên | MSSV | Xác nhận |
|---|---|---|
| Phan Minh Nguyệt Anh | 24110004 | ☑ |
| Nguyễn Bảo Ngân | 24110034 | ☑ |
