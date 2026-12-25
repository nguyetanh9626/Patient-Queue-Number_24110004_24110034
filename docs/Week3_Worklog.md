# Tổng kết Week 3 (từ 22/12 đến 24/12/2026)

Repo: https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034

## 1. Công việc đã thực hiện trong tuần và trạng thái thực tế trên AWS

- **Đã triển khai và kiểm chứng thật trên AWS Learner Lab (`040942503357`, `us-east-1`, ngày 23/12/2026):**
  - Lấy số atomic counter (`TC03` 20/20 không trùng), retry `requestId`, tra cứu phiếu, API danh sách phiếu `GET /queues/{id}/tickets`, gọi số đẩy WebSocket (`NTQ-025` gửi tới 2 màn hình).
  - Bảo vệ route nhân viên đợt triển khai 23/12 bằng **API Key (`pqs-staff-key`, `x-api-key`)**: `W3-AUTH` chặn 403 khi thiếu key, 200 khi có key (`evidence/Week3/Testing/test_output_w3_20261223_0947.txt`).
  - Thông báo **Amazon SNS Email Filter Policy** gửi riêng thành công cho 2 hộp thư khác nhau (`NTQ-028`, `NHI-012`); kiểm tra thực tế **SNS SMS** bị Learner Lab chặn `PinpointSmsVoiceV2` (`AuthorizationError`, lưu tại `evidence/Week3/SNS/02_sms_pinpoint_authorization_error_learner_lab.jpg`).
  - **CloudWatch** đã triển khai thật gồm **4 Alarm ở trạng thái `OK`** (`pqs-rest-api-5xx`, `pqs-lambda-errors`, `pqs-lambda-throttles`, `pqs-sns-publish-failed`) và **Dashboard `pqs-dashboard`** (`evidence/Week3/CloudWatch/01_cloudshell_4alarms_ok_dashboard.jpg`, `02_pqs_dashboard_console.jpg`), cập nhật stack `pqs-week2` không mất dữ liệu DynamoDB.
- **Đã hoàn thiện trong mã nguồn, `backend/template.yaml` và PASS 16/16 unit test cục bộ (`moto`), CHƯA triển khai lên AWS:**
  - Nâng cấp xác thực nhân viên sang **API Gateway Lambda Token Authorizer (`pqs-StaffAuthorizer`, `POST /staff/login`, `Authorization: Bearer <token>`)**, gỡ bỏ `StaffApiKey`/`StaffUsagePlan` thừa để tránh chồng chéo; ẩn mục nhân viên khỏi trang chủ `index.html`; bỏ mục `Cài đặt ca trực`.
  - Mã xác minh 6 ký tự (`accessCode`) khi tra cứu phiếu (`GET /tickets/{id}?code=...`, giữ tương thích ngược phiếu cũ Week 2).
  - Bổ sung `requestId` trong log JSON, 2 metric EMF `CallsMade`/`WaitingCount` và đồng bộ `tests/run-aws-tests.sh` sang Bearer token. Các ca `W3-TC04..TC06` bản Bearer sẽ chạy trên AWS trong đợt triển khai tiếp theo.
- **Vấn đề gặp phải & cách xử lý:**
  - **Không gửi được SMS thật qua Amazon SNS trên Learner Lab:** Tài khoản `040942503357` bị chặn `PinpointSmsVoiceV2` (`AuthorizationError`) → giữ tích hợp ở chế độ `SMS_MODE=test` (`TEST_MODE_NOT_SENT`, không giả lập thành công), lưu ảnh lỗi làm minh chứng và ưu tiên **Email SNS Filter Policy**.
  - **SNS Email bắt buộc `Confirm subscription`:** Hướng dẫn rõ trên phiếu điện tử sau khi lấy số; đã kiểm chứng nhận thư thật cho 2 hộp thư riêng.
  - **Chồng chéo giữa `API Key` và `Lambda Authorizer`:** Gỡ bỏ `StaffApiKey`/`StaffUsagePlan` thừa trong code/template, đồng bộ sang `pqs-StaffAuthorizer` (sẽ deploy thay thế bản 23/12 trên AWS).
  - **Lỗi `action` sai kiểu (500) & mất thông báo khi SNS lỗi:** Kiểm tra `isinstance(action, str)` trả `400`; gỡ dấu `notifiedAt` có điều kiện khi publish lỗi.
  - **Tiến độ commit:** Ngày 22/12 nhóm làm cục bộ chưa push và dồn commit thành 2 đợt vào 23/12 và 24/12. Từ Week 4 nhóm cam kết commit và push rải đều ngay sau từng phần việc thực tế.

## 2. Công việc cụ thể của từng thành viên (kèm đường dẫn commit)

### Phan Minh Nguyệt Anh – 24110004 (6 commit)

| Ngày | Công việc | Số giờ | Đường dẫn commit |
|---|---|---|---|
| 22/12 | Rà soát hiện trạng Week 2, so sánh Cognito vs API Gateway Lambda Authorizer; bổ sung mã xác minh 6 ký tự (`accessCode`) trong `create_ticket.py`, `get_ticket.py` và đăng ký Email SNS Filter Policy *(viết cục bộ ngày 22/12, commit ngày 23/12)* | 2,0 | https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034/commit/e78c7e8 |
| 23/12 | Viết `backend/lambda/staff_auth.py` (`POST /staff/login`, Lambda Token Authorizer HMAC-SHA256); chạy `deploy.sh` trên CloudShell (bản 23/12 không mất dữ liệu); kiểm thử phân quyền API và chụp minh chứng API Gateway, Lambda | 2,5 | https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034/commit/9e81779 |
| 24/12 | Cập nhật trang chủ `frontend/index.html` (chỉ hiển thị lấy số và màn hình gọi số); nâng cấp `api.js`, `staff/dashboard.html`, `staff-dashboard.js` (form đăng nhập Bearer token, mở khóa 3 nút quản lý, bỏ mục cài đặt ca trực, tải bảng phiếu 1 request) | 2,0 | https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034/commit/ce9e3c4 |
| 24/12 | Cập nhật giao diện Kiosk (`patient/kiosk.html`, `patient-kiosk.js`), Tra cứu phiếu (`patient/ticket.html`, `patient-ticket.js` nhập `accessCode`, Email/SĐT) và Màn hình gọi số (`display.js`, `display/*.html`) | 1,5 | https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034/commit/21b0486 |
| 24/12 | Đồng bộ `README.md`, `docs/API_Contract.md` và hoàn thiện bộ 5 tài liệu Week 3 (`Week3_Report.md`, `Week3_Test_Report.md`, `Week3_Worklog.md`, `Week3_Deployment_Guide.md`, `Week3_AI_Declaration.md`) | 1,5 | https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034/commit/2cfbfe5 và https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034/commit/07b869a |

### Nguyễn Bảo Ngân – 24110034 (5 commit)

| Ngày | Công việc | Số giờ | Đường dẫn commit |
|---|---|---|---|
| 22/12 | Bổ sung log JSON cấu trúc, metric EMF, chuẩn hóa SĐT Việt Nam (`+84`/`0`), email và mở rộng CORS trong `common.py`, `ws_connect.py`, `ws_disconnect.py` *(viết cục bộ ngày 22/12, commit ngày 23/12)* | 1,25 | https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034/commit/4abb0c3 |
| 22/12 | Xây dựng API `GET /queues/{queueId}/tickets` trong `get_queue.py`; bổ sung `recall`, `finish`, `PATCH /queues/{queueId}` (`isOpen`), xử lý lỗi WebSocket/SNS sau transaction và tích hợp SNS SMS (`test`/`live`) trong `call_next.py` *(viết cục bộ ngày 22/12, commit ngày 23/12)* | 1,5 | https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034/commit/2bcadac |
| 23/12 | Cập nhật IaC trong `backend/template.yaml` và `aws/deployment-scripts/deploy.sh` (Authorizer, CORS `AllowedOrigin`, 4 CloudWatch Alarm đủ tag `Project`/`Owner`, Dashboard `pqs-dashboard`, log retention 14 ngày); kiểm tra giới hạn `PinpointSmsVoiceV2`, test WebSocket + Email SNS Filter Policy trên 2 hộp thư riêng (`NTQ-028`, `NHI-012`), chụp ảnh CloudWatch/DynamoDB/WebSocket/SNS | 3,0 | https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034/commit/5cd7340 |
| 24/12 | Gỡ `StaffApiKey` thừa, thêm `requestId` log & metric `CallsMade`/`WaitingCount`; mở rộng bộ 16 unit test cục bộ (`tests/test_lambda_local.py`) và đồng bộ `tests/run-aws-tests.sh` sang Bearer token & `accessCode` | 2,0 | https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034/commit/2c18401 |
| 24/12 | Tổng hợp đủ 8 thư mục minh chứng (`12 ảnh`, `3 file CLI`) vào `evidence/Week3/`, hoàn thiện 14 test cases trong `Week3_Test_Report.md` và rà soát `Week3_Worklog.md` | 1,75 | https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034/commit/97017f5 |

## 3. Số giờ làm việc của từng thành viên

| Sinh viên | Số dòng công việc | Số commit | Tổng số giờ Week 3 | Yêu cầu ≥ 8 giờ |
|---|---|---|---|---|
| Phan Minh Nguyệt Anh – 24110004 | 5 | 6 | 9,5 | Đạt |
| Nguyễn Bảo Ngân – 24110034 | 5 | 5 | 9,5 | Đạt |
| **Tổng nhóm** | 10 | **11** | **19,0** | |

## 4. Kế hoạch thực hiện trong tuần tiếp theo (Week 4)

| Việc | Người phụ trách |
|---|---|
| Triển khai `pqs-StaffAuthorizer` & `accessCode` lên AWS CloudShell (`deploy.sh` kèm `STAFF_PASSWORD`), chạy `tests/run-aws-tests.sh` bằng Bearer token để kiểm chứng `W3-TC04..TC06` trên AWS và chụp đầy đủ ảnh minh chứng Authorizer, đăng nhập nhân viên, `accessCode` | Phan Minh Nguyệt Anh |
| Chụp lại ảnh 2 màn hình TV khác phòng khám (cô lập WebSocket), kiểm tra metric `CallsMade`/`WaitingCount` trên CloudWatch, đánh giá chi phí AWS Learner Lab và chuẩn bị quy trình dọn dẹp tài nguyên sau bảo vệ | Nguyễn Bảo Ngân |
| Vẽ sơ đồ kiến trúc v2 khớp hệ thống triển khai; hoàn thiện báo cáo tổng kết đồ án, slide thuyết trình và diễn tập demo; commit rải đều theo tiến độ thực từng buổi | Hai người cùng làm |
