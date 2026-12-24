# Tổng kết Week 3 (từ 22/12 đến 24/12/2026)

## 1. Công việc đã thực hiện trong tuần

- **Bảo mật và phân quyền:** Thống nhất một cơ chế xác thực duy nhất tại API Gateway là **Lambda Token Authorizer (`pqs-StaffAuthorizer`) + `POST /staff/login`** (`Authorization: Bearer <token>`, ký HMAC-SHA256); gỡ bỏ `StaffApiKey`/`StaffUsagePlan` thừa để không chồng chéo; ẩn mục nhân viên khỏi trang chủ `index.html`; thu hẹp CORS qua tham số `AllowedOrigin`.
- **Mã xác minh tra cứu phiếu (`accessCode`):** Phiếu mới sinh mã 6 ký tự; `GET /tickets/{id}?code=...` kiểm tra khớp mã (trả `403` nếu thiếu/sai, giữ tương thích ngược cho phiếu cũ Week 2).
- **Hoàn thiện API & Giao diện:** Bổ sung `GET /queues/{id}/tickets` (tải danh sách phiếu 1 request thay vì 40 request), mở khóa 3 nút `Gọi lại` (`recall`), `Hoàn thành riêng` (`finish`), `Tạm dừng / mở lại` (`PATCH /queues/{id}`), bỏ mục `Cài đặt ca trực` ngoài phạm vi Phase 1, và nâng cấp WebSocket tự nối lại (backoff `3s → 30s`).
- **Thông báo Amazon SNS:** Triển khai thành công Email riêng theo từng phiếu bằng **SNS Filter Policy** (`NTQ-028`, `NHI-012` gửi đúng tới 2 hộp thư khác nhau); kiểm tra thực tế trên Learner Lab xác nhận AWS chặn `PinpointSmsVoiceV2` cho SNS SMS → giữ chế độ `SMS_MODE=test` (`TEST_MODE_NOT_SENT`, không giả lập thành công) và ưu tiên kênh Email.
- **Giám sát CloudWatch & IaC:** Cấu hình bằng CloudFormation (`backend/template.yaml`) gồm 4 Alarm (đủ tag `Project`/`Owner`, trạng thái `OK`), Dashboard `pqs-dashboard`, log JSON kèm `requestId`, metric EMF (`TicketsIssued`, `CallsMade`, `WaitingCount`, `WsMessagesSent`, `SnsPublished`, `SnsPublishFailed`) và log retention 14 ngày; cập nhật stack không mất dữ liệu DynamoDB.
- **Kiểm thử & Minh chứng:** 16/16 unit test cục bộ đạt; kiểm thử trên AWS ngày 23/12 đạt lấy số, atomic counter 20/20 không trùng, gọi số, WebSocket, SNS Filter Policy, CloudWatch; cập nhật `tests/run-aws-tests.sh` và bảng 14 test cases trong `Week3_Test_Report.md`; thu thập đủ 8 thư mục minh chứng `evidence/Week3/`.
- **Vấn đề gặp phải & cách xử lý:**
  - **Không gửi được SMS thật qua Amazon SNS trên Learner Lab:** Tài khoản `040942503357` bị chặn `PinpointSmsVoiceV2` (`AuthorizationError`) → giữ tích hợp ở chế độ `SMS_MODE=test` (`TEST_MODE_NOT_SENT`, không giả lập thành công), lưu ảnh lỗi làm minh chứng và ưu tiên **Email SNS Filter Policy**.
  - **SNS Email bắt buộc `Confirm subscription`:** Hướng dẫn rõ trên phiếu điện tử sau khi lấy số; đã kiểm chứng nhận thư thật cho 2 hộp thư riêng.
  - **Chồng chéo giữa `API Key` và `Lambda Authorizer`:** Gỡ bỏ `StaffApiKey`/`StaffUsagePlan` thừa, đồng bộ toàn bộ sang `pqs-StaffAuthorizer` (`Bearer token`).
  - **Lỗi `action` sai kiểu (500) & mất thông báo khi SNS lỗi:** Kiểm tra `isinstance(action, str)` trả `400`; gỡ dấu `notifiedAt` có điều kiện khi publish lỗi.
  - **Lỗi `Failed to fetch` khi bấm nút mới chưa deploy & CloudShell chặn upload trùng file zip:** Bổ sung `OPTIONS` preflight (`PATCH`, `Authorization`), xóa file zip cũ trước khi upload lại.

## 2. Công việc cụ thể của từng thành viên

### Phan Minh Nguyệt Anh – 24110004

| Ngày | Công việc | Số giờ |
|---|---|---|
| 22/12 | Rà soát hiện trạng Week 2, so sánh Cognito vs API Gateway Lambda Authorizer; bổ sung mã xác minh 6 ký tự (`accessCode`) trong `create_ticket.py`, `get_ticket.py` và đăng ký Email SNS Filter Policy | 2,0 |
| 23/12 | Viết `backend/lambda/staff_auth.py` (`POST /staff/login`, Lambda Token Authorizer HMAC-SHA256); chạy `deploy.sh` trên CloudShell cập nhật stack `pqs-week2` không mất dữ liệu; kiểm thử phân quyền API và chụp minh chứng API Gateway, Lambda | 2,5 |
| 24/12 | Cập nhật trang chủ `frontend/index.html` (chỉ hiển thị lấy số và màn hình gọi số); nâng cấp `api.js`, `staff/dashboard.html`, `staff-dashboard.js` (form đăng nhập Bearer token, mở khóa 3 nút quản lý, bỏ mục cài đặt ca trực, tải bảng phiếu 1 request) | 2,0 |
| 24/12 | Cập nhật giao diện Kiosk (`patient/kiosk.html`, `patient-kiosk.js`), Tra cứu phiếu (`patient/ticket.html`, `patient-ticket.js` nhập `accessCode`, Email/SĐT) và Màn hình gọi số (`display.js`, `display/*.html`) | 1,5 |
| 24/12 | Đồng bộ `README.md`, `docs/API_Contract.md` và hoàn thiện bộ 5 tài liệu Week 3 (`Week3_Report.md`, `Week3_Test_Report.md`, `Week3_Worklog.md`, `Week3_Deployment_Guide.md`, `Week3_AI_Declaration.md`) | 1,5 |

### Nguyễn Bảo Ngân – 24110034

| Ngày | Công việc | Số giờ |
|---|---|---|
| 22/12 | Bổ sung log JSON cấu trúc kèm `requestId`, metric EMF (`TicketsIssued`, `CallsMade`, `WaitingCount`), chuẩn hóa SĐT Việt Nam (`+84`/`0`), email và mở rộng CORS trong `common.py`, `ws_connect.py`, `ws_disconnect.py` | 1,25 |
| 22/12 | Xây dựng API `GET /queues/{queueId}/tickets` trong `get_queue.py`; bổ sung `recall`, `finish`, `PATCH /queues/{queueId}` (`isOpen`), xử lý lỗi WebSocket/SNS sau transaction và tích hợp SNS SMS (`test`/`live`) trong `call_next.py` | 1,5 |
| 23/12 | Cập nhật IaC trong `backend/template.yaml` và `aws/deployment-scripts/deploy.sh`: gắn `pqs-StaffAuthorizer`, gỡ `StaffApiKey` thừa, thu hẹp CORS `AllowedOrigin`, 4 CloudWatch Alarm (đủ tag `Project`/`Owner`), Dashboard `pqs-dashboard` và log retention 14 ngày | 1,5 |
| 23/12 | Kiểm tra giới hạn `PinpointSmsVoiceV2` của SNS SMS trên Learner Lab; kiểm thử WebSocket + Email SNS Filter Policy trên 2 hộp thư riêng (`NTQ-028`, `NHI-012`); chụp minh chứng CloudWatch, DynamoDB, WebSocket, SNS | 1,5 |
| 24/12 | Mở rộng bộ 16 unit test cục bộ (`tests/test_lambda_local.py`) và đồng bộ script kiểm thử AWS (`tests/run-aws-tests.sh`) sang Bearer token & `accessCode` | 2,0 |
| 24/12 | Tổng hợp đủ 8 thư mục minh chứng vào `evidence/Week3/`, hoàn thiện 14 test cases trong `Week3_Test_Report.md` và rà soát `Week3_Worklog.md` | 1,75 |

## 3. Số giờ làm việc của từng thành viên

| Sinh viên | Số dòng công việc | Tổng số giờ Week 3 | Yêu cầu ≥ 8 giờ |
|---|---|---|---|
| Phan Minh Nguyệt Anh – 24110004 | 5 | 9,5 | Đạt |
| Nguyễn Bảo Ngân – 24110034 | 6 | 9,5 | Đạt |
| **Tổng nhóm** | 11 | **19,0** | |

## 4. Kế hoạch thực hiện trong tuần tiếp theo (Week 4)

| Việc | Người phụ trách |
|---|---|
| Vẽ sơ đồ kiến trúc v2 khớp với hệ thống đã triển khai (Lambda Authorizer, CloudWatch, SNS Filter Policy) | Hai người cùng làm |
| Deploy bản `pqs-StaffAuthorizer` & `accessCode` lên CloudShell, chạy `run-aws-tests.sh` và bổ sung ảnh minh chứng Authorizer | Phan Minh Nguyệt Anh |
| Đánh giá chi phí AWS Learner Lab, kiểm tra metric `CallsMade`/`WaitingCount` trên CloudWatch và chuẩn bị quy trình dọn dẹp tài nguyên | Nguyễn Bảo Ngân |
| Hoàn thiện báo cáo tổng kết đồ án, slide thuyết trình và diễn tập demo trực tiếp với giảng viên | Hai người cùng làm |
