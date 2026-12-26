# Real-Time Patient Queue Number System for Medical Consultations

Đồ án môn **Cloud Computing** (đợt 2 – HK1 2026-2027) – GVHD: **Huỳnh Xuân Phụng**.

| Thông tin | Nội dung |
|---|---|
| Sinh viên 1 | Phan Minh Nguyệt Anh – 24110004 |
| Sinh viên 2 | Nguyễn Bảo Ngân – 24110034 |
| Môi trường | AWS Academy Learner Lab, Region `us-east-1`, tài khoản chung `040942503357` |
| Thời gian | 4 tuần – hiện tại: **Week 4** |

## 1. Giới thiệu

Hệ thống lấy số thứ tự và gọi bệnh nhân cho phòng khám:

- Người bệnh chọn phòng khám trên kiosk, bấm **Lấy số**, nhận số thứ tự, số người đang chờ phía trước và thời gian chờ ước tính.
- Nhân viên bấm **Gọi số tiếp theo** trên trang quầy nhân viên.
- Màn hình phòng chờ tự cập nhật số đang gọi qua WebSocket, không cần tải lại trang.
- Người bệnh có đăng ký nhận thông báo SNS khi còn 3 lượt nữa là đến mình.

Mục tiêu và phạm vi: [docs/Project_Overview.md](docs/Project_Overview.md). Toàn bộ dữ liệu là **dữ liệu giả lập**, không có thông tin bệnh nhân thật.

## 2. Kiến trúc và dịch vụ AWS

Serverless, không có máy chủ chạy liên tục:

| Dịch vụ | Dùng cho |
|---|---|
| Amazon S3 | Lưu web tĩnh trong bucket riêng tư (Learner Lab chặn CloudFront OAC/OAI nên giao diện chạy trên máy, gọi API thật) |
| API Gateway REST API `pqs-rest-api` | Lấy số, xem hàng đợi/phiếu/thống kê, gọi số |
| API Gateway WebSocket API `pqs-ws-api` | Đẩy số mới tới màn hình gọi số |
| AWS Lambda (Python 3.12, role **LabRole**) | 7 function xử lý nghiệp vụ & `pqs-StaffAuthorizer` (đăng nhập + Lambda Token Authorizer) |
| Amazon CloudWatch | Dashboard `pqs-dashboard`, 4 Alarm (`OK`), log JSON có `requestId`, metric EMF, log retention 14 ngày |
| Amazon DynamoDB (On-Demand) | `pqs-Queues`, `pqs-Tickets`, `pqs-Connections` |
| Amazon SNS `pqs-notify` + SNS SMS | Thông báo sắp đến lượt (Email Topic + tích hợp SMS SĐT Việt Nam `+84` với chế độ `live`/`test` do Learner Lab chặn `PinpointSmsVoiceV2`) |
| AWS CloudFormation | Dựng toàn bộ tài nguyên Week 2 từ `backend/template.yaml` |

Sơ đồ kiến trúc v2 (Week 4 – khớp hệ thống thực tế): ![Sơ đồ kiến trúc v2](architecture/PatientQueue_Architecture_v2.png)

*(Sơ đồ v1 Week 1 lưu tại [architecture/PatientQueue_Architecture.png](architecture/PatientQueue_Architecture.png); file chỉnh sửa v2: [architecture/PatientQueue_Architecture_v2.drawio](architecture/PatientQueue_Architecture_v2.drawio).)*

Lý do chọn dịch vụ: [docs/AWS_Services_List.md](docs/AWS_Services_List.md). Mô tả luồng: [docs/Architecture_Description.md](docs/Architecture_Description.md). Các điểm Week 2 khác sơ đồ v1: [docs/Week2_Report.md](docs/Week2_Report.md) mục 2.

## 3. Cấu trúc thư mục

```
├── README.md
├── architecture/              Sơ đồ kiến trúc (.drawio + .png)
├── backend/
│   ├── template.yaml          CloudFormation: DynamoDB, Lambda, REST API, WebSocket API, SNS (CloudFront: tùy chọn, tắt mặc định)
│   ├── lambda/                Code Python dùng chung cho 7 Lambda (mỗi function 1 file handler)
│   └── test-events/           Event mẫu để bấm Test trên Lambda Console
├── frontend/                  Web tĩnh, chia 3 khu vực (xem mục 7)
│   ├── index.html             Trang chủ: chỉ điều hướng tới 3 khu vực
│   ├── patient/               Người bệnh: kiosk.html (lấy số), ticket.html (theo dõi phiếu)
│   ├── staff/                 Nhân viên y tế: dashboard.html (quản lý hàng đợi)
│   ├── display/               Màn hình TV: noi-tong-quat.html, nhi-khoa.html, tai-mui-hong.html
│   ├── data/                  appointments-demo.json (lịch hẹn THỬ NGHIỆM cho kiosk)
│   └── assets/                style.css, api.js (REST + WebSocket dùng chung), 1 file JS cho mỗi trang
├── database/                  Thiết kế DynamoDB + dữ liệu mẫu
├── aws/                       Ghi chú triển khai, resource inventory, script Week 1
│   └── deployment-scripts/    deploy.sh (Week 2)
├── tests/                     Kịch bản kiểm thử, kết quả, test logic local, script test trên AWS
├── docs/                      Tài liệu, báo cáo tuần, khai báo AI, phụ lục worklog Week 1
├── report/Week2/             Báo cáo Week 2 và phụ lục worklog, khai báo AI (Word)
└── evidence/                  Week1/, Week2/ (ảnh và output CLI)
```

## 4. Lambda và API

| Lambda | Handler | Route |
|---|---|---|
| `pqs-StaffAuthorizer` | `staff_auth.handler` | `POST /staff/login` + API Gateway Lambda Token Authorizer (`Bearer <token>`) |
| `pqs-CreateTicket` | `create_ticket.handler` | `POST /queues/{queueId}/tickets` |
| `pqs-GetQueue` | `get_queue.handler` | `GET /queues`, `GET /queues/{queueId}`, `GET /queues/{queueId}/statistics`, `GET /queues/{queueId}/tickets` |
| `pqs-GetTicket` | `get_ticket.handler` | `GET /tickets/{ticketId}?code=<accessCode>` |
| `pqs-CallNext` | `call_next.handler` | `POST /queues/{queueId}/call-next` (`complete`/`skip`/`recall`/`finish`/`recall-skipped`), `PATCH /queues/{queueId}` |
| `pqs-WebSocketConnect` | `ws_connect.handler` | WebSocket `$connect` (`?queueId=...`) |
| `pqs-WebSocketDisconnect` | `ws_disconnect.handler` | WebSocket `$disconnect` |

Ví dụ:

```bash
curl -X POST "$API/queues/noi-tong-quat/tickets" -H 'Content-Type: application/json' -d '{"notify":true}'
# 201 {"ticketId":"noi-tong-quat-1","displayNumber":"NTQ-001","peopleAhead":0,"estimatedWaitMinutes":0,...}
curl "$API/queues/noi-tong-quat"                 # số đang gọi, danh sách chờ, waitingCount
curl "$API/tickets/noi-tong-quat-1"              # trạng thái phiếu, thời gian chờ ước tính
curl -X POST "$API/queues/noi-tong-quat/call-next" -d '{"action":"complete"}'   # hoặc "skip"
curl "$API/queues/noi-tong-quat/statistics"
```

Mã lỗi: `400` dữ liệu sai, `404` không có phòng khám/phiếu, `409` hết người chờ hoặc hai nhân viên bấm cùng lúc, `500` lỗi lưu dữ liệu.

**Thời gian chờ ước tính** = số người đang chờ phía trước × `avgServiceMinutes` của phòng khám. `avgServiceMinutes` là dữ liệu giả lập (10/8/12 phút). Đây là ước tính, không phải thời gian chính xác.

## 5. Triển khai (AWS CloudShell)

Không cần cài AWS CLI hay copy access key ra máy cá nhân.

1. Learner Lab → **Start Lab** → **AWS**, kiểm tra Region **us-east-1**. Mở **CloudShell**.
2. Lấy code:
   ```bash
   git clone https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034.git
   cd Patient-Queue-Number_24110004_24110034
   ```
3. Triển khai (bucket Week 1 phải có sẵn):
   ```bash
   export NOTIFY_EMAIL="email-thu-nghiem-cua-nhom"   # không ghi email vào Git
   bash aws/deployment-scripts/deploy.sh 2>&1 | tee deploy_output_$(date +%Y%m%d_%H%M).txt
   ```
   Script in ra `RestApiUrl`, `WebSocketUrl` và upload web vào `s3://<bucket>/web/` (bucket riêng tư).
4. Mở email, bấm **Confirm subscription**.
5. Chạy giao diện trên máy (mục 7).

Mặc định không tạo CloudFront vì Learner Lab chặn quyền `cloudfront:CreateOriginAccessControl` và OAI (đã thử 16/12/2026). Chi tiết, lỗi thường gặp: [aws/deployment_notes.md](aws/deployment_notes.md).

## 6. Kiểm thử

- Logic trên máy (không cần AWS): `pip install "moto[dynamodb]" boto3` rồi `python -m unittest tests/test_lambda_local.py -v`.
- Trên AWS: `bash tests/run-aws-tests.sh 2>&1 | tee test_output_$(date +%Y%m%d_%H%M).txt` (REST API, dữ liệu sai, retry, 20 request lấy số đồng thời).
- WebSocket, SNS, giao diện: làm theo [tests/test-cases.md](tests/test-cases.md). Ghi kết quả vào [tests/test-results.md](tests/test-results.md).

## 7. Chạy giao diện trên máy cá nhân

Copy `frontend/config.example.js` thành `frontend/config.js`, điền `API_URL`, `WS_URL` từ Outputs của stack, rồi:

```bash
cd frontend && python -m http.server 8080    # mở http://localhost:8080/
```

| Khu vực | Địa chỉ | Dùng API |
|---|---|---|
| Trang chủ | `/index.html` | – (chỉ điều hướng) |
| Người bệnh – lấy số | `/patient/kiosk.html` | `GET /queues`, `GET /queues/{id}`, `POST /queues/{id}/tickets` |
| Người bệnh – tra cứu phiếu | `/patient/ticket.html` hoặc `?id=<ticketId>` | `GET /tickets/{id}` + WebSocket |
| Nhân viên y tế | `/staff/dashboard.html` | `GET /queues`, `GET /queues/{id}`, `GET /queues/{id}/statistics`, `POST /queues/{id}/call-next` + WebSocket |
| Màn hình gọi số | `/display/noi-tong-quat.html`, `/display/nhi-khoa.html`, `/display/tai-mui-hong.html` | `GET /queues`, `GET /queues/{id}` + WebSocket |

Kiosk có luồng "Đã có lịch hẹn" dùng file `frontend/data/appointments-demo.json`. Đây là **dữ liệu thử nghiệm** (mã `LH-TEST-01` đến `LH-TEST-03`), không phải lịch hẹn thật. Danh sách chức năng, API còn thiếu và kết quả kiểm thử của bản nâng cấp: [docs/Frontend_Upgrade_Report.md](docs/Frontend_Upgrade_Report.md).

Hợp đồng API (endpoint, dữ liệu, WebSocket message) ghi trong [docs/API_Contract.md](docs/API_Contract.md). Các trang cũ `kiosk.html`, `staff.html`, `display.html?queueId=…`, `ticket.html?id=…` vẫn mở được, vì chúng tự chuyển hướng sang trang mới.

Trang nhân viên (`staff/dashboard.html`) đã được bảo vệ bằng **API Gateway Lambda Token Authorizer (`pqs-StaffAuthorizer`, `POST /staff/login` → `Authorization: Bearer <token>`)** và vẫn giữ không đưa lên S3 (`deploy.sh` loại trừ `staff/`). Toàn bộ các nút quản lý (**Gọi số tiếp theo**, **Bỏ qua lượt**, **Gọi lại**, **Hoàn thành riêng**, **Tạm dừng / mở lại nhận số**, và **Gọi lại phiếu đã bỏ qua ≤ 10 lượt**) đều đã mở khóa và hoạt động với API AWS thật.

## 8. Bảo mật

- Lambda chạy bằng **LabRole**; không tạo IAM user/group/role.
- Bucket S3 giữ **Block Public Access** đủ 4 mục và SSE-S3, không có bucket policy công khai.
- Không có access key, mật khẩu, email trong code. `frontend/config.js` chỉ chứa URL API (công khai), được `.gitignore`.
- Phiếu không lưu tên, email hay thông tin sức khỏe. Khi người bệnh tùy chọn nhập số điện thoại nhận SMS (`0...`/`+84...`), backend chuẩn hóa sang E.164 (`+84...`), lưu trong `pqs-Tickets` và chỉ trả/ghi log dạng đã che (`+84912***678`).
- **Bảo vệ API nhân viên (Week 3):** Các route nhân viên (`POST /queues/{id}/call-next`, `PATCH /queues/{id}`, `GET /queues/{id}/statistics`, `GET /queues/{id}/tickets`) được bảo vệ bằng **API Gateway Lambda Token Authorizer (`pqs-StaffAuthorizer`, `POST /staff/login` → `Authorization: Bearer <token>`)**. Trang chủ `index.html` chỉ hiển thị khu vực lấy số và màn hình gọi số.
- **Mã xác minh tra cứu phiếu (Week 3):** Phiếu mới sinh kèm `accessCode` 6 ký tự; `GET /tickets/{id}?code=...` kiểm tra khớp mã (phiếu cũ Week 2 vẫn tương thích).
- **Giới hạn SNS SMS trên Learner Lab:** Tài khoản `040942503357` bị AWS chặn quyền `PinpointSmsVoiceV2` (`sms-voice:DescribeAccountAttributes`, `sms-voice:DescribeSpendLimits` → `AuthorizationError`). Mặc định `SMS_MODE=test` ghi `TEST_MODE_NOT_SENT` (không giả lập gửi thành công); đặt `SMS_MODE=live` để gọi `sns.publish(PhoneNumber=...)` thật trên tài khoản AWS hỗ trợ SMS.

## 9. Dọn dẹp

Cuối mỗi buổi lab: các dịch vụ đều trả tiền theo lượt dùng, không có EC2/NAT nên chỉ cần **End Lab**. Xóa hẳn (khi kết thúc dự án hoặc muốn dựng lại):

```bash
aws cloudformation delete-stack --stack-name pqs-week2      # xóa bảng, Lambda, API, SNS
aws cloudformation wait stack-delete-complete --stack-name pqs-week2
aws s3 rm s3://pqs-web-<AccountId>-us-east-1/web/ --recursive
aws s3 rm s3://pqs-web-<AccountId>-us-east-1/deploy/ --recursive
```

Lưu ý: xóa stack sẽ **xóa cả dữ liệu** trong 3 bảng DynamoDB. Bucket Week 1 không thuộc stack nên không bị xóa.

## 10. Tiến độ

| Tuần | Nội dung | Trạng thái |
|---|---|---|
| Week 1 | Tìm hiểu dịch vụ, kiến trúc v1, Git, tagging plan, S3 bucket, kiểm tra VPC/LabRole | Hoàn thành – [docs/Week1_Report.md](docs/Week1_Report.md) |
| Week 2 | Backend serverless trên AWS, giao diện 3 khu vực, kiểm thử | Đã triển khai stack `pqs-week2` (16/12/2026) và kiểm thử TC01–TC10 trên AWS. Code đã commit, worklog đã điền giờ – xem [docs/Week2_Report.md](docs/Week2_Report.md) |
| Week 3 | Tích hợp, bảo mật (Lambda Authorizer, CORS, `accessCode`), CloudWatch, IaC, SNS Filter Policy | Hoàn thành – [docs/Week3_Report.md](docs/Week3_Report.md), [docs/Week3_Test_Report.md](docs/Week3_Test_Report.md), [docs/Week3_Worklog.md](docs/Week3_Worklog.md) |
| Week 4 | Hoàn thiện Phase 1 (tái dùng Gmail SNS, gọi lại phiếu `SKIPPED` ≤ 10 lượt, sơ đồ kiến trúc v2, kiểm thử, chi phí, báo cáo, kịch bản demo) | Đang hoàn tất bàn giao – [docs/Week4_Report.md](docs/Week4_Report.md), [docs/Week4_Test_Report.md](docs/Week4_Test_Report.md), [docs/Week4_Worklog.md](docs/Week4_Worklog.md), [docs/Week4_Demo_Script.md](docs/Week4_Demo_Script.md), [docs/Phase1_Acceptance_Checklist.md](docs/Phase1_Acceptance_Checklist.md) |

Còn lại trước khi nộp Week 4: nhóm chụp bổ sung ảnh minh chứng Week 4 (`evidence/Week4/`), điền số liệu chi phí thực từ Billing/Learner Lab, bổ sung giờ làm việc thực tế đủ ≥ 8 giờ/sinh viên vào `Week4_Worklog.md` và quay video demo (≤ 10 phút) theo [docs/Week4_Demo_Script.md](docs/Week4_Demo_Script.md).
