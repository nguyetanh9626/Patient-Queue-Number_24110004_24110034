# Báo cáo Week 3 – Tích hợp, Bảo mật, Giám sát CloudWatch và IaC

| Thông tin | Nội dung |
|---|---|
| Đề tài | Real-Time Patient Queue Number System for Medical Consultations |
| Giảng viên hướng dẫn | Huỳnh Xuân Phụng |
| Nhóm thực hiện | 24110004 – Phan Minh Nguyệt Anh; 24110034 – Nguyễn Bảo Ngân |
| Môi trường | AWS Academy Learner Lab, Region `us-east-1`, tài khoản `040942503357`, stack `pqs-week2` |

## 1. Mục tiêu, phạm vi và trạng thái thực tế trên AWS (lưu ý quan trọng)

Bám sát 4 trọng tâm của Week 3 trong phạm vi Phase 1 (Integration, Security, Monitoring, Automation/IaC). Để tránh hiểu nhầm giữa mã nguồn cục bộ và hệ thống đang chạy trên AWS:
- **Bản đã triển khai và kiểm chứng thật trên AWS Learner Lab (23/12/2026):** sử dụng **API Key (`pqs-staff-key`, `x-api-key`)**, **4 CloudWatch Alarm ở trạng thái `OK`** + **Dashboard `pqs-dashboard`**, WebSocket thời gian thực, **SNS Email Filter Policy** (2 hộp thư riêng `NTQ-028`, `NHI-012`) và 20/20 atomic counter không trùng (`evidence/Week3/`).
- **Bản nâng cấp hoàn thiện trong mã nguồn + `backend/template.yaml` + PASS 16/16 unit test cục bộ (`moto`), CHƯA triển khai lên AWS:** thay `API Key` bằng **API Gateway Lambda Token Authorizer (`pqs-StaffAuthorizer`, `POST /staff/login`, `Bearer token`)**, thêm mã xác minh **`accessCode`** 6 ký tự khi tra cứu phiếu và 2 metric EMF `CallsMade`/`WaitingCount`. Các ca `W3-TC04`, `W3-TC05`, `W3-TC06` (bản Bearer) sẽ chạy trên AWS sau khi triển khai lại stack `pqs-week2`.

## 2. Những nội dung đã hoàn thiện trong Week 3

### A. Tích hợp hệ thống (Integration)
- Bổ sung API `GET /queues/{queueId}/tickets?status=&limit=` trong `backend/lambda/get_queue.py` và chuyển `staff-dashboard.js` từ tối đa 40 request `GET /tickets/{id}` xuống **1 request duy nhất**, giảm tải Lambda và tránh throttling Learner Lab.
- Mở khóa đủ 3 thao tác quản lý trên `pqs-CallNext` & Dashboard nhân viên: **Gọi lại (`recall`)**, **Hoàn thành riêng (`finish`)**, **Tạm dừng / mở lại nhận số (`PATCH /queues/{queueId}`)**, đều phát WebSocket cập nhật ngay màn hình TV.
- Nâng cấp WebSocket: bọc `broadcast()` trong `try/except` sau transaction để lỗi đẩy WebSocket không làm API trả 500; client `api.js` tự nối lại theo exponential backoff `3s → 30s`.
- Nâng cấp Amazon SNS:
  - **Email riêng từng phiếu (đã chạy thật trên AWS 23/12):** `create_ticket.py` đăng ký `sns.subscribe()` kèm **SNS Filter Policy** theo `ticketId`; đã xác minh thực tế phiếu `NTQ-028` và `NHI-012` gửi đúng tới 2 hộp thư khác nhau.
  - **SNS SMS cho SĐT Việt Nam (`+84`/`0`):** đã kiểm tra thực tế trên CloudShell ngày 23/12 lúc 17:29 — tài khoản Learner Lab `040942503357` bị AWS chặn quyền `PinpointSmsVoiceV2` (`sms-voice:DescribeAccountAttributes`, `DescribeSpendLimits` → `AuthorizationError`). Hệ thống giữ phần tích hợp SNS SMS ở chế độ `SMS_MODE=test` (`TEST_MODE_NOT_SENT`, **không giả lập gửi thành công**) và ưu tiên **Email Notification** đang hoạt động ổn định.
  - Sửa lỗi mất thông báo SNS: gỡ dấu `notifiedAt` có điều kiện nếu `sns.publish()` gặp lỗi để thử lại ở lượt sau.

### B. Bảo mật và phân quyền (Security)
- **Thống nhất phương án bảo mật:** Đợt triển khai thử đầu ngày 23/12 sử dụng `API Key` (`pqs-staff-key`). Sau khi rà soát theo đúng phân công Week 3, nhóm **chuyển hẳn sang API Gateway Lambda Token Authorizer (`pqs-StaffAuthorizer`) + `POST /staff/login`** (Bearer Token ký HMAC-SHA256, hạn 8 giờ) và **gỡ bỏ `StaffApiKey`/`StaffUsagePlan` khỏi `template.yaml`** để không chồng chéo 2 cơ chế.
- **Lý do chọn Lambda Authorizer thay vì Cognito:** Không cần tạo thêm User Pool/App Client/Hosted UI, dùng lại `LabRole` có sẵn, chi phí 0 USD, 100% Python stdlib (`hmac`/`hashlib`), phù hợp giới hạn Learner Lab.
- **Phân tách quyền truy cập:**
  - *Trang chủ (`frontend/index.html`):* chỉ hiển thị **Lấy số khám** và **Màn hình gọi số** (bỏ mục Nhân viên y tế).
  - *Route nhân viên (bảo vệ tại API Gateway bởi `pqs-StaffAuthorizer`):* `POST /queues/{id}/call-next`, `PATCH /queues/{id}`, `GET /queues/{id}/statistics`, `GET /queues/{id}/tickets`. Thiếu/sai/hết hạn token → API Gateway chặn `401`/`403` trước khi gọi Lambda.
  - *Route người bệnh & màn hình chờ (công khai):* `GET /queues`, `GET /queues/{id}`, `POST /queues/{id}/tickets`, `GET /tickets/{id}?code=...`, WebSocket.
- **Mã xác minh tra cứu phiếu (`accessCode`):** Phiếu mới tự sinh mã 6 ký tự in trên phiếu; `GET /tickets/{id}?code=...` trả `403` nếu thiếu/sai mã (phiếu cũ Week 2 không có `accessCode` vẫn tương thích).
- **Không hardcode bí mật:** `StaffPassword` và `AuthSecret` truyền qua biến môi trường lúc deploy (`NoEcho: true`), token chỉ lưu tạm trong `sessionStorage` của trình duyệt.
- **CORS & S3:** Tham số `AllowedOrigin` trong `template.yaml` (mặc định `*`, thu hẹp `http://localhost:8080` khi deploy); bucket S3 giữ riêng tư (Block Public Access đủ 4 mục), không bật CloudFront OAC.

### C. Giám sát bằng CloudWatch (Monitoring)
- **Đã có và hoạt động trên AWS (23/12):** 4 Alarm (`pqs-rest-api-5xx`, `pqs-lambda-errors`, `pqs-lambda-throttles`, `pqs-sns-publish-failed` – đều trạng thái `OK`), Dashboard `pqs-dashboard`, log retention 14 ngày.
- **Bổ sung hoàn thiện trong code/IaC:** thêm `requestId` (`context.aws_request_id`) vào mọi dòng log JSON để truy vết request; thêm 2 metric EMF nghiệp vụ **`CallsMade`** và **`WaitingCount`**; đưa `pqs-StaffAuthorizer` vào các widget Lambda & Logs Insights của `pqs-dashboard`; gắn đủ tag `Project` + `Owner` cho cả 4 Alarm.

### D. Tự động hóa & IaC (Automation)
- Toàn bộ tài nguyên AWS (3 bảng DynamoDB, 7 Lambda dùng `LabRole`, REST API + Authorizer, WebSocket API, SNS, 4 CloudWatch Alarm, Dashboard) được khai báo trong `backend/template.yaml` và triển khai lại bằng `aws/deployment-scripts/deploy.sh` mà **không mất dữ liệu DynamoDB** (`Bang da co 3 phong kham -> khong ghi de`).
- `deploy.sh` kiểm tra Region (`us-east-1`/`us-west-2`), kiểm tra bucket Week 1, cảnh báo nếu chưa đặt `STAFF_PASSWORD`, tự tạo stage deployment REST API và đặt log retention 14 ngày.

## 3. Phân biệt trạng thái triển khai thực tế trên AWS vs cục bộ

| Nhóm chức năng | Trạng thái hiện tại |
|---|---|
| Lấy số (atomic counter 20/20), tra cứu phiếu, gọi số, WebSocket, SNS Email Filter Policy (2 hộp thư riêng), CloudWatch 4 Alarm `OK` + `pqs-dashboard`, deploy không mất dữ liệu | **Đã triển khai và kiểm chứng thật trên AWS (23/12/2026)**, có minh chứng trong `evidence/Week3/` |
| SNS SMS cho SĐT Việt Nam (`+84`) | **Đã kiểm tra thật trên AWS (23/12):** Learner Lab chặn `PinpointSmsVoiceV2` (`AuthorizationError`); giữ tích hợp chế độ `test` (`TEST_MODE_NOT_SENT`) |
| `pqs-StaffAuthorizer` (`POST /staff/login`, Bearer token), gỡ `StaffApiKey` thừa, mã xác minh `accessCode`, metric EMF `CallsMade`/`WaitingCount` & `requestId` log | **Đã hoàn thiện trong source code, `template.yaml` và PASS 16/16 unit test cục bộ (`moto`)**; **chưa deploy lại lên AWS** (chờ nhóm xác nhận deploy kèm `STAFF_PASSWORD`) |

## 4. Những vấn đề gặp phải và cách xử lý

| Vấn đề gặp phải | Nguyên nhân | Cách xử lý |
|---|---|---|
| **Không gửi được SMS thật về SĐT Việt Nam (`+84`) qua Amazon SNS** | Kiểm tra thực tế trên CloudShell (17:29 ngày 23/12) cho thấy tài khoản AWS Academy Learner Lab `040942503357` chặn dịch vụ `PinpointSmsVoiceV2` (`AuthorizationError`: không có quyền `sms-voice:DescribeAccountAttributes`, `DescribeSpendLimits`); ngoài ra SMS quốc tế về VN cần Brandname và tính phí ~\$0,08–\$0,10/tin | Không cố vượt quyền và không giả lập gửi thành công. Giữ tích hợp SNS SMS với chế độ mặc định `SMS_MODE=test` (ghi trạng thái `TEST_MODE_NOT_SENT` + nội dung mẫu `smsPreview`), lưu ảnh lỗi thật vào `evidence/Week3/SNS/02_sms_pinpoint_authorization_error_learner_lab.jpg`, và ưu tiên dùng **Email SNS Filter Policy** (đã chạy thật cho 2 hộp thư riêng) |
| **Amazon SNS bắt buộc bấm `Confirm subscription` khi đăng ký Email mới** | Quy định chống spam bắt buộc của AWS SNS (không tắt được; còn Amazon SES ở Learner Lab bị giới hạn Sandbox) | Hiển thị hướng dẫn rõ trên phiếu khám điện tử sau khi lấy số để người bệnh mở Gmail bấm **Confirm subscription**; đã xác minh nhận email thật cho riêng `NTQ-028` và `NHI-012` |
| **Chồng chéo 2 cơ chế bảo mật (`API Key` vs `Lambda Authorizer`)** | Giai đoạn đầu ngày 23/12 triển khai bằng `StaffApiKey`/`x-api-key`, sau đó nâng cấp lên `pqs-StaffAuthorizer` nhưng tài nguyên `StaffApiKey`/`StaffUsagePlan` và tài liệu cũ còn sót lại | Gỡ sạch `StaffApiKey`, `StaffUsagePlan`, `StaffUsagePlanKey` khỏi `template.yaml`, `deploy.sh` và đồng bộ toàn bộ `run-aws-tests.sh` + tài liệu sang một cơ chế duy nhất: **API Gateway Lambda Token Authorizer (`Authorization: Bearer <token>`)** |
| **Giao diện báo `Failed to fetch` khi bấm `Tạm dừng nhận số` hoặc `Đăng nhập`** | Frontend chạy cục bộ đã gọi route mới (`PATCH /queues/{id}`, `POST /staff/login`) trước khi cập nhật stack lên AWS nên API Gateway từ chối CORS preflight `OPTIONS` | Bổ sung đầy đủ `OPTIONS` preflight (cho `PATCH` và `Authorization`) trong `template.yaml`, đóng gói triển khai lại trên CloudShell và kiểm tra đồng bộ sau deploy |
| **Lỗi `action` sai kiểu dữ liệu & mất thông báo khi SNS lỗi** | Gửi `{"action": ["skip"]}` gây HTTP 500 (`unhashable type`); `sns.publish()` lỗi trước đây vẫn giữ `notifiedAt` làm phiếu không bao giờ được gửi lại | Kiểm tra `isinstance(action, str)` trả `400`; gỡ dấu `notifiedAt` có điều kiện khi publish lỗi để thử gửi lại ở lượt sau; bổ sung unit test xác minh |
| **Trang nhân viên gọi API khi chưa đăng nhập & tải bảng phiếu bằng 40 request** | Bấm sidebar/Tải lại trước khi xác thực vẫn gọi `loadQueues()`; đọc từng phiếu lẻ dễ chạm giới hạn 10 Lambda đồng thời | Ẩn toàn bộ khu vực quản lý khi chưa có Bearer token và thay bằng 1 request `GET /queues/{id}/tickets?limit=50` |
| **CloudShell báo lỗi không cho upload ghi đè file zip trùng tên** | CloudShell chặn upload nếu file `~/pqs-week3-deploy.zip` đã tồn tại | Xóa file cũ (`rm -f ~/pqs-week3-deploy.zip`) trước khi upload bản mới hoặc đồng bộ qua `git pull` |

## 5. Danh sách minh chứng Week 3 đã thu thập (`evidence/Week3/`)

| STT | Hạng mục | Nội dung minh chứng | File |
|---|---|---|---|
| 1 | API Gateway | Kết quả deploy Week 3 (CORS `http://localhost:8080`, tags) | `evidence/Week3/API_Gateway/01_deploy_w3_apikey_cors_tags.jpg` |
| 2 | API Gateway | Cấu hình bảo vệ API đợt triển khai 23/12 (`pqs-staff-key`, ẩn giá trị) | `evidence/Week3/API_Gateway/02_staff_apikey_usageplan.jpg` |
| 3 | Lambda | Danh sách 6 function `pqs-*` cập nhật 23/12 (`Python 3.12`, `LabRole`) | `evidence/Week3/Lambda/01_functions_list_w3.jpg` |
| 4 | DynamoDB | Bảng `pqs-Tickets` lưu `NHI-012` (`emailMasked`, `emailStatus`) | `evidence/Week3/DynamoDB/01_pqs_tickets_nhi_012.jpg` |
| 5 | DynamoDB | Bảng `pqs-Tickets` lưu `NTQ-028` và bản ghi chống trùng `REQ#...` (TTL) | `evidence/Week3/DynamoDB/02_pqs_tickets_ntq_028_ttl.jpg` |
| 6 | WebSocket | Dashboard gọi `NTQ-025` (gửi 2 màn hình) + phiếu `NTQ-028` tự cập nhật | `evidence/Week3/WebSocket/01_staff_call_NTQ-025_ticket_NTQ-028_live_sns.jpg` |
| 7 | SNS | Email thật nhận riêng cho `NTQ-028` (SNS Filter Policy, 17:55 23/12) | `evidence/Week3/SNS/01_email_received_NTQ-028_filter_policy.jpg` |
| 8 | SNS | Email thật nhận riêng cho `NHI-012` ở hộp thư thứ 2 (17:54 23/12) | `evidence/Week3/SNS/03_email_received_NHI-012_separate_email.jpg` |
| 9 | SNS (Giới hạn) | CloudShell báo `AuthorizationError` chặn `PinpointSmsVoiceV2` cho SNS SMS | `evidence/Week3/SNS/02_sms_pinpoint_authorization_error_learner_lab.jpg` |
| 10 | CloudWatch | 4 CloudWatch Alarm trạng thái `OK` + Dashboard `pqs-dashboard` + `TC03` 20/20 | `evidence/Week3/CloudWatch/01_cloudshell_4alarms_ok_dashboard.jpg` |
| 11 | CloudWatch | Giao diện Dashboard `pqs-dashboard` với dữ liệu thực tế | `evidence/Week3/CloudWatch/02_pqs_dashboard_console.jpg` |
| 12 | Frontend | Dashboard phòng Nhi khoa (`NHI-009`) + trang tra cứu phiếu `NHI-012` | `evidence/Week3/Frontend/01_staff_nhi_009_and_ticket_nhi_012.jpg` |
| 13 | Testing | Output CLI deploy, kiểm thử AWS (23/12) và 16 unit test cục bộ | `evidence/Week3/Testing/deploy_output_w3_20261223_0941.txt`, `test_output_w3_20261223_0947.txt`, `local_unittest_20261223.txt` |

## 6. Kế hoạch tiếp theo
1. Triển khai bản cập nhật `pqs-StaffAuthorizer` + `accessCode` + metric `CallsMade`/`WaitingCount` lên AWS CloudShell theo `docs/Week3_Deployment_Guide.md`.
2. Chạy `bash tests/run-aws-tests.sh` kèm `STAFF_PASSWORD`, chụp bổ sung ảnh minh chứng cho đăng nhập nhân viên, Authorizer chặn 401/403, `accessCode` và 2 màn hình TV khác phòng khám.
3. Chuẩn bị sơ đồ kiến trúc v2, đánh giá chi phí và diễn tập demo Week 4.
