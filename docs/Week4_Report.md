# Báo cáo Tổng kết Week 4 (Hoàn thiện Phase 1) – Patient Queue System

| Thông tin | Nội dung |
|---|---|
| Đề tài | Real-Time Patient Queue Number System for Medical Consultations |
| Môn học | Cloud Computing – Đợt 2, HK1 2026–2027 |
| Giảng viên hướng dẫn | Huỳnh Xuân Phụng |
| Nhóm thực hiện | 24110004 – Phan Minh Nguyệt Anh; 24110034 – Nguyễn Bảo Ngân |
| Môi trường AWS | AWS Academy Learner Lab · Account `040942503357` · Region `us-east-1` · Stack `pqs-week2` |
| Link Google Drive *(Báo cáo Word/PDF & Video Demo)* | [Thư mục nộp bài P887_24110004_24110034](https://drive.google.com/drive/folders/1psaaJ19-K7kg5Oc43M9D8u8php4Q7b5O?usp=sharing) *(không push file Word/Video dung lượng lớn lên Git)* |

---

## 1. Tổng quan kết quả đạt được sau 4 tuần (Phase 1)

Nhóm đã xây dựng và triển khai hệ thống lấy số thứ tự và gọi khám bệnh theo thời gian thực theo kiến trúc **Serverless trên AWS** (không sử dụng EC2, không dùng NAT Gateway, chỉ dùng IAM Role `LabRole` có sẵn của Learner Lab):

- **Người bệnh:** chọn phòng khám trên Kiosk (`patient/kiosk.html`), lấy số thứ tự không trùng (DynamoDB atomic counter), nhận mã phiếu kèm mã xác minh 6 ký tự (`accessCode`), xem số người chờ phía trước, thời gian chờ ước tính và theo dõi phiếu tự cập nhật qua WebSocket (`patient/ticket.html`).
- **Nhân viên y tế:** đăng nhập qua `POST /staff/login` (`staff/dashboard.html`), quản lý hàng đợi (gọi số tiếp theo, bỏ qua lượt, gọi lại số đang gọi, hoàn thành riêng, tạm dừng/mở lại nhận số, gọi lại phiếu đã bỏ qua trong giới hạn trễ ≤ 10 lượt) và xem thống kê theo phòng khám/ca làm việc.
- **Màn hình TV phòng chờ:** hiển thị số đang gọi và danh sách chờ riêng cho từng phòng khám (`display/noi-tong-quat.html`, `nhi-khoa.html`, `tai-mui-hong.html`), tự cập nhật tức thì qua WebSocket, cô lập giữa các phòng khám.
- **Thông báo, bảo mật & giám sát:** Amazon SNS Email Filter Policy gửi riêng theo từng phiếu; bảo vệ 4 route nhân viên bằng **API Gateway Lambda Token Authorizer (`pqs-StaffAuthorizer`)**; giám sát bằng **CloudWatch Logs (JSON có `requestId`, retention 14 ngày)**, **Dashboard `pqs-dashboard`** và **4 CloudWatch Alarms (`OK`)**; quản lý hạ tầng bằng **CloudFormation (`backend/template.yaml`)**.

Toàn bộ dữ liệu sử dụng trong hệ thống là **dữ liệu giả lập**, không lưu thông tin bệnh nhân thật.

---

## 2. Sơ đồ kiến trúc AWS v2 (khớp hệ thống thực tế)

![Sơ đồ kiến trúc AWS v2](../architecture/PatientQueue_Architecture_v2.png)

File nguồn chỉnh sửa được: `architecture/PatientQueue_Architecture_v2.drawio`.

So với sơ đồ v1 (Week 1), sơ đồ v2 phản ánh đúng thực tế triển khai ở Week 3–4:
- Có đủ **7 Lambda functions** (`pqs-StaffAuthorizer`, `pqs-CreateTicket`, `pqs-GetQueue`, `pqs-GetTicket`, `pqs-CallNext`, `pqs-WebSocketConnect`, `pqs-WebSocketDisconnect`), tất cả chạy Python 3.12 với `LabRole`.
- Thể hiện rõ **cơ chế xác thực** bằng API Gateway Lambda Token Authorizer (`Authorization: Bearer <token>`) cho 4 route quản lý, thay cho API Key thử nghiệm ban đầu.
- Thể hiện rõ **WebSocket `pqs-ws-api`** (`$connect`, `$disconnect`, Management API đẩy `QUEUE_UPDATE` cô lập theo `queueId`).
- Thể hiện rõ **S3 bucket riêng tư** (không bật CloudFront OAC do giới hạn Learner Lab) và giao diện chạy cục bộ kết nối trực tiếp API AWS thật.
- Thể hiện đầy đủ **CloudWatch Logs, EMF (`PatientQueue`), Dashboard `pqs-dashboard` và 4 Alarms**.

---

## 3. Vấn đề Amazon S3 và phương án triển khai Frontend

- **Cấu hình S3 hiện tại:** Bucket `pqs-web-040942503357-us-east-1` được tạo từ Week 1, bật đủ **4/4 mục Block Public Access**, bật mã hóa **SSE-S3 (AES256)** và gắn đầy đủ tag `Project=PatientQueueSystem`, `Owner=PhanMinhNguyetAnh`. Script `deploy.sh` đồng bộ mã web tĩnh (trừ thư mục `staff/`) vào `s3://.../web/` và gói zip Lambda vào `s3://.../deploy/`.
- **Giới hạn kỹ thuật của Learner Lab:** Khi thử bật CloudFront kèm Origin Access Control (OAC) hoặc OAI ngày 16/12/2026, AWS trả lỗi từ chối quyền `cloudfront:CreateOriginAccessControl` / OAI (`evidence/Week2/deploy_output_20261216_0639.txt`).
- **Quyết định của nhóm:** **Giữ nguyên Block Public Access 4/4** (không mở công khai bucket S3 để tránh rủi ro bảo mật và vi phạm yêu cầu giảng viên) và không tạo thêm dịch vụ phát sinh chi phí như EC2 hay Amplify.
- **Phương án chạy thay thế & kiểm chứng:** Nhóm chạy web tĩnh trên máy cá nhân bằng `cd frontend && python -m http.server 8080`, cấu hình `frontend/config.js` trỏ trực tiếp vào `RestApiUrl` (`414ygqbd1a`) và `WebSocketUrl` (`08zltz3wki`) thật trên AWS. Mọi thao tác lấy số, đăng nhập, gọi số, WebSocket, SNS đều xử lý và lưu dữ liệu thật trong DynamoDB trên tài khoản `040942503357`.

---

## 4. Amazon SNS Notification (Email vs giới hạn SMS)

| Kênh thông báo | Trạng thái thực tế | Chi tiết kỹ thuật & kiểm chứng |
|---|---|---|
| **SNS Email (`pqs-notify` + Filter Policy)** | **Đã triển khai và kiểm thử thành công trên AWS** | Khi người bệnh nhập email trên Kiosk, `pqs-CreateTicket` đăng ký SNS Subscription kèm `FilterPolicy: {"ticketId": [ticketId]}`. Ở Week 4, nhóm bổ sung xử lý tái sử dụng cùng 1 Gmail: nếu email đã xác nhận trước đó, backend tự tìm subscription và gộp thêm `ticketId` mới vào `FilterPolicy` (`emailStatus: "CONFIRMED"`), không bị lỗi trùng thuộc tính. Khi nhân viên gọi số và phiếu vào nhóm **≤ 3 lượt chờ** (`NOTIFY_AHEAD=3`), `pqs-CallNext` gửi email 1 lần (chống trùng bằng `notifiedAt`, nếu publish lỗi thì gỡ `notifiedAt` để thử lại lượt sau). Đã nhận email thật cho `NTQ-028`, `NHI-012` (23/12) và `NTQ-046` (26/12). |
| **SNS SMS (SĐT Việt Nam `+84`)** | **Chưa thể gửi SMS thật do giới hạn quyền Learner Lab** | Kiểm tra thực tế trên CloudShell (23/12) cho thấy tài khoản `040942503357` bị AWS chặn quyền `PinpointSmsVoiceV2` (`sms-voice:DescribeAccountAttributes`, `DescribeSpendLimits` → `AuthorizationError`, lưu tại `evidence/Week3/SNS/02_sms_pinpoint_authorization_error_learner_lab.jpg`). Nhóm không vượt quyền và không giả lập gửi thành công: backend giữ chế độ mặc định `SMS_MODE=test` (chuẩn hóa SĐT `+84`, che số hiển thị `+84912***678`, ghi `TEST_MODE_NOT_SENT` kèm nội dung mẫu `smsPreview` trong DynamoDB). |

---

## 5. Bảo mật, Giám sát CloudWatch và IaC

- **Bảo mật & phân quyền:**
  - Thống nhất một cơ chế duy nhất cho 4 route quản lý (`POST /queues/{id}/call-next`, `PATCH /queues/{id}`, `GET /queues/{id}/statistics`, `GET /queues/{id}/tickets`): **API Gateway Lambda Token Authorizer (`pqs-StaffAuthorizer`)** xác thực `Authorization: Bearer <token>` (ký HMAC-SHA256, cấp bởi `POST /staff/login`, lưu tạm trong `sessionStorage`). Đã gỡ bỏ hoàn toàn `StaffApiKey`/`StaffUsagePlan` cũ.
  - Phiếu mới tự sinh mã xác minh 6 ký tự (`accessCode`); tra cứu `GET /tickets/{id}?code=...` trả `403` nếu thiếu/sai mã (giữ tương thích phiếu cũ Week 2).
  - Không hardcode mật khẩu hay access key trong Git; `StaffPassword`/`AuthSecret` truyền qua biến môi trường (`NoEcho: true`) khi chạy `deploy.sh`.
- **Giám sát CloudWatch:**
  - 7 Log Groups (`/aws/lambda/pqs-*`) ghi log JSON có `requestId`, đặt thời gian lưu 14 ngày để tránh tốn chi phí.
  - Metric nghiệp vụ EMF dưới namespace `PatientQueue` (`TicketsIssued`, `CallsMade`, `WaitingCount`, `WsMessagesSent`, `SnsPublished`, `SnsPublishFailed`, `WsBroadcastErrors`).
  - Dashboard `pqs-dashboard` (7 widgets) và 4 Alarms (`pqs-rest-api-5xx`, `pqs-lambda-errors`, `pqs-lambda-throttles`, `pqs-sns-publish-failed`) đều ở trạng thái `OK`.
- **IaC (`backend/template.yaml` + `aws/deployment-scripts/deploy.sh`):**
  - Đã xóa khóa `TOPIC_ARN` khai báo trùng ở `CallNextFunction` và thêm biến `MAX_RECALL_SKIPPED_TURNS: "10"`.
  - Cập nhật stack `pqs-week2` nhiều lần (23/12, 25/12) không làm mất dữ liệu trong 3 bảng DynamoDB.

---

## 6. Kết quả kiểm thử Week 4

Chi tiết xem tại [docs/Week4_Test_Report.md](Week4_Test_Report.md):
- **Unit test cục bộ (`tests/test_lambda_local.py`):** **PASS 18/18 test cases** (đã bổ sung test tái dùng Gmail trên SNS, test gọi lại phiếu `SKIPPED` trong/ngoài giới hạn 10 lượt, và test vòng đời phiếu `WAITING > 3 → WAITING ≤ 3 + SNS → CALLED`).
- **14 Test Cases Week 3 (`W3-TC01` → `W3-TC14`):** Đã PASS trên AWS (23/12 & 25/12), ngoại trừ SNS SMS bị giới hạn quyền Learner Lab (đã ghi rõ).
- **7 Test Cases bổ sung Week 4 (`W4-TC01` → `W4-TC07`):** Đã kiểm chứng thật trên AWS ngày 27/12 và lưu đầy đủ **10 ảnh minh chứng** tại `evidence/Week4/` (6/7 PASS trực tiếp trên AWS, `W4-TC03` quá 10 lượt PASS trên unit test cục bộ).

---

## 7. Rà soát AWS Tags và bảng theo dõi chi phí

### 7.1. Rà soát Tags
Toàn bộ tài nguyên do nhóm tạo (S3 bucket, CloudFormation stack `pqs-week2`, 3 bảng DynamoDB, 7 Lambda functions, REST API, WebSocket API, SNS Topic `pqs-notify`, 4 CloudWatch Alarms) đều gắn tag **`Project=PatientQueueSystem`** và **`Owner`** (`PhanMinhNguyetAnh` hoặc `NguyenBaoNgan`), nằm trong Region **`us-east-1`**. Chi tiết danh sách đầy đủ xem tại [aws/resource_inventory.md](../aws/resource_inventory.md).

### 7.2. Dịch vụ có thể phát sinh chi phí & hướng dẫn kiểm tra
Hệ thống dùng hoàn toàn Serverless trả theo lượt dùng (Pay-per-request), **không có EC2, RDS hay NAT Gateway chạy liên tục**, nên chi phí phát sinh ở mức rất thấp (chủ yếu nằm trong Free Tier hoặc vài cent trên credit Learner Lab):

- **Cách kiểm tra chi phí thực tế trên AWS Learner Lab:**
  1. Ở trang **AWS Academy Learner Lab** (trước khi bấm AWS), xem mục **Total Credits / Remaining Credits** (thường cấp \$50 hoặc \$100) để biết tổng số tiền đã tiêu hao.
  2. Trong **AWS Console**, mở **Billing and Cost Management** → **Bills** hoặc **Cost Explorer** (lưu ý: một số tài khoản Learner Lab có thể hạn chế quyền Cost Explorer; nếu bị chặn `AccessDenied`, ghi chú rõ và lấy số liệu từ thanh credit của Learner Lab).

| Dịch vụ AWS | Mô hình tính phí | Ghi chú tối ưu đã áp dụng | Chi phí thực tế (Dec 2026) |
|---|---|---|---|
| Amazon CloudWatch | Log ingestion/storage + 4 Alarms + 1 Dashboard | Đặt log retention 14 ngày để tránh tích lũy dung lượng | ~\$0,55 |
| API Gateway (REST + WebSocket) | Số request + phút kết nối WS | Dùng 1 stage `prod`, không bật cache trả phí | ~\$0,04 |
| AWS Lambda (7 functions) | Số lượt gọi + GB-giây | RAM 128 MB, timeout 10–15s, 1 request `/tickets` thay 40 request | ~\$0,01 |
| Amazon DynamoDB (3 bảng) | On-Demand (RRU/WRU) | Dùng TTL tự xóa bản ghi `REQ#` (24h) và `pqs-Connections` (3h) | ~\$0,00 |
| Amazon S3 & SNS (`pqs-notify`) | Lưu trữ KB + 1.000 email/tháng miễn phí | Chỉ lưu vài chục KB web/zip; tắt SMS thật (`SMS_MODE=test`) | ~\$0,00 |
| **Tổng chi phí thực tế (Billing & Cost Explorer)** | **Ghi nhận ngày 28/12/2026 (`evidence/Week4/11_aws_billing_cost_summary_0.61_20261228.jpg`, `12_aws_cost_explorer_by_service_20261228.jpg`)** | **Forecast hết tháng \$0,84 · Còn lại ~\$49,4 / \$50,0** | **\$0,61 / \$50,00** |

---

## 8. Hạn chế còn tồn tại và hướng phát triển

### Hạn chế hiện tại (ghi nhận trung thực)
1. **Frontend chưa truy cập công khai qua HTTPS từ S3/CloudFront:** Do Learner Lab chặn CloudFront OAC/OAI và nhóm giữ nguyên S3 Block Public Access 4/4 nên hiện chạy giao diện trên máy cục bộ (`localhost:8080`) gọi API AWS thật.
2. **SNS SMS chưa gửi được tin nhắn thật về số điện thoại Việt Nam:** Do Learner Lab chặn quyền `PinpointSmsVoiceV2` (`AuthorizationError`), hệ thống chỉ chạy chế độ `SMS_MODE=test`.
3. **SNS Email yêu cầu `Confirm subscription`:** Người bệnh mới phải mở email xác nhận lần đầu trước khi nhận thông báo (giới hạn mặc định của Amazon SNS; Amazon SES trên Learner Lab bị giới hạn Sandbox).
4. **Dữ liệu đặt lịch hẹn trên Kiosk là dữ liệu thử nghiệm:** Luồng “Đã có lịch hẹn” dùng file tĩnh `frontend/data/appointments-demo.json`, chưa kết nối hệ thống đặt lịch thật.
5. **Chưa có quản lý nhiều tài khoản nhân viên / phân quyền chi tiết theo bác sĩ hoặc phòng khám:** Hiện dùng 1 tài khoản nhân viên cấu hình qua biến môi trường khi deploy.

### Hướng phát triển (Phase 2 / môi trường AWS chính thức)
- Triển khai trên tài khoản AWS chính thức: bật `EnableCloudFront=true` (CloudFront + OAC) cho S3 bucket riêng tư, dùng Amazon Cognito quản lý nhiều tài khoản nhân viên theo từng chuyên khoa, chuyển gửi email sang Amazon SES (Production) để không cần bước `Confirm subscription`, và kích hoạt SNS SMS `SMS_MODE=live` với Sender ID hợp lệ.
- Lưu thống kê tổng hợp theo ngày/ca ở backend và bổ sung màn hình in phiếu nhiệt / quét mã QR tra cứu nhanh.

---

## 9. Quy trình dọn dẹp tài nguyên AWS (CHỈ thực hiện SAU KHI hoàn thành demo và bảo vệ)

> **Lưu ý:** Không chạy các lệnh dưới đây trước khi quay video demo và chấm bài xong, vì xóa stack sẽ xóa toàn bộ dữ liệu trong 3 bảng DynamoDB.

1. Hằng ngày sau mỗi buổi lab: chỉ cần bấm **End Lab** trên AWS Academy (hệ thống Serverless không có EC2/NAT chạy nền).
2. Khi kết thúc môn học và đã nộp đầy đủ minh chứng, chạy trên CloudShell:
   ```bash
   ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
   aws cloudformation delete-stack --stack-name pqs-week2
   aws cloudformation wait stack-delete-complete --stack-name pqs-week2
   aws s3 rm "s3://pqs-web-${ACCOUNT_ID}-us-east-1/web/" --recursive
   aws s3 rm "s3://pqs-web-${ACCOUNT_ID}-us-east-1/deploy/" --recursive
   ```
3. Kiểm tra lại bằng `aws resourcegroupstaggingapi get-resources --tag-filters Key=Project,Values=PatientQueueSystem` để xác nhận đã dọn sạch tài nguyên của stack.
