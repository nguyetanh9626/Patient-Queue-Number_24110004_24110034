# Danh sách minh chứng Week 3 – Patient Queue System

Mỗi ảnh chụp trên AWS Console cần hiển thị rõ **Account ID (`0409-4250-3357`)**, **Region (`us-east-1`)**, **thời gian chụp** (đồng hồ hệ thống), **tên dịch vụ/tài nguyên** và **kết quả thực tế**. Không để lộ mật khẩu hoặc Bearer token.

| Thư mục | Minh chứng đã có (23/12/2026) | Ảnh cần chụp bổ sung sau khi deploy bản Authorizer |
|---|---|---|
| `Lambda/` | `01_functions_list_w3.jpg` | Ảnh danh sách có đủ 7 Lambda (thêm `pqs-StaffAuthorizer`) + truy vấn Logs Insights thấy trường `requestId` |
| `API_Gateway/` | `01_deploy_w3_apikey_cors_tags.jpg`, `02_staff_apikey_usageplan.jpg` *(bản API Key 23/12)* | Ảnh **API Gateway → Authorizers (`staff_auth`)** và route `POST /staff/login` |
| `DynamoDB/` | `01_pqs_tickets_nhi_012.jpg`, `02_pqs_tickets_ntq_028_ttl.jpg` | Ảnh item phiếu mới có trường `accessCode` 6 ký tự |
| `WebSocket/` | `01_staff_call_NTQ-025_ticket_NTQ-028_live_sns.jpg` | Ảnh 2 màn hình TV của 2 phòng khám khác nhau chứng minh không nhận nhầm thông báo |
| `SNS/` | `01_email_received_NTQ-028_filter_policy.jpg`, `02_sms_pinpoint_authorization_error_learner_lab.jpg`, `03_email_received_NHI-012_separate_email.jpg` | Đã đủ (Email Filter Policy 2 hộp thư riêng + bằng chứng Learner Lab chặn `PinpointSmsVoiceV2`) |
| `CloudWatch/` | `01_cloudshell_4alarms_ok_dashboard.jpg`, `02_pqs_dashboard_console.jpg` | Ảnh **CloudWatch → Alarms** (4 alarm `OK` trên Web Console) + widget `CallsMade`/`WaitingCount` sau deploy |
| `Frontend/` | `01_staff_nhi_009_and_ticket_nhi_012.jpg` | Ảnh trang chủ 2 khu vực, form **Đăng nhập nhân viên** (sai mật khẩu báo 401 & đăng nhập thành công), Kiosk hiện `accessCode` và Tra cứu báo 403 khi sai mã |
| `Testing/` | `deploy_output_w3_20261223_0941.txt`, `test_output_w3_20261223_0947.txt`, `local_unittest_20261223.txt` | Lưu thêm `deploy_output_w3_*.txt` và `test_output_w3_*.txt` sau khi chạy `run-aws-tests.sh` bản Authorizer |
