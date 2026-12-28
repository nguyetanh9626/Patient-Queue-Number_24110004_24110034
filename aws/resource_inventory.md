# Danh sách tài nguyên AWS (Resource Inventory)

Cập nhật mỗi khi tạo hoặc xóa tài nguyên. Chỉ ghi giá trị **thật** lấy từ Console/CLI.

- **Account ID:** `040942503357` (tài khoản AWS Academy Learner Lab dùng chung của nhóm)
- **Region:** `us-east-1`
- **CloudFormation Stack:** `pqs-week2` (`EnableCloudFront=false`)

## 1. Tài nguyên dự án đang hoạt động (Tag `Project=PatientQueueSystem`)

| # | Loại tài nguyên | Tên / ID | Region | Tag `Project` | Tag `Owner` | Trạng thái | Ghi chú / Minh chứng |
|---|---|---|---|---|---|---|---|
| 1 | Amazon S3 Bucket | `pqs-web-040942503357-us-east-1` | `us-east-1` | `PatientQueueSystem` | `PhanMinhNguyetAnh` | **Đang hoạt động** | Bật đủ 4 mục Block Public Access, mã hóa SSE-S3 (AES256); chứa `web/` (không có `staff/`) và `deploy/` (zip Lambda). Không gắn CloudFront vì Learner Lab chặn OAC/OAI (`evidence/Week1/S3/`, `evidence/Week2/S3/`). |
| 2 | CloudFormation Stack | `pqs-week2` | `us-east-1` | `PatientQueueSystem` | *(theo từng tài nguyên)* | **Đang hoạt động** (`UPDATE_COMPLETE`) | Tạo từ `backend/template.yaml` ngày 16/12, cập nhật 23/12 và 25/12 không mất dữ liệu (`evidence/Week3/Testing/deploy_output_auth_20261225_0304.txt`). |
| 3 | DynamoDB Table | `pqs-Queues` (On-Demand) | `us-east-1` | `PatientQueueSystem` | `NguyenBaoNgan` | **Đang hoạt động** | Lưu 3 phòng khám, bộ đếm `lastIssued`, `currentNumber`, `maxCalledNumber` (Week 4), `isOpen`. |
| 4 | DynamoDB Table | `pqs-Tickets` (On-Demand, TTL `expiresAt`) | `us-east-1` | `PatientQueueSystem` | `NguyenBaoNgan` | **Đang hoạt động** | Lưu phiếu khám (`WAITING`/`CALLED`/`COMPLETED`/`SKIPPED`), `accessCode`, `emailMasked`/`emailStatus`, `phoneNumber`/`smsStatus`, và bản ghi chống trùng `REQ#<requestId>`. |
| 5 | DynamoDB Table | `pqs-Connections` (On-Demand, GSI `queueId-index`, TTL `expiresAt`) | `us-east-1` | `PatientQueueSystem` | `NguyenBaoNgan` | **Đang hoạt động** | Lưu `connectionId` WebSocket theo `queueId`. |
| 6 | AWS Lambda | `pqs-CreateTicket`, `pqs-GetQueue`, `pqs-GetTicket` | `us-east-1` | `PatientQueueSystem` | `PhanMinhNguyetAnh` | **Đang hoạt động** | Python 3.12, role `LabRole`. Đã cập nhật `pqs-CreateTicket` và `pqs-GetQueue` ngày 26/12 (Week 4). |
| 7 | AWS Lambda | `pqs-CallNext`, `pqs-WebSocketConnect`, `pqs-WebSocketDisconnect` | `us-east-1` | `PatientQueueSystem` | `NguyenBaoNgan` | **Đang hoạt động** | Python 3.12, role `LabRole`. Đã cập nhật `pqs-CallNext` ngày 26/12 (`recall-skipped` ≤ 10 lượt). |
| 8 | AWS Lambda | `pqs-StaffAuthorizer` | `us-east-1` | `PatientQueueSystem` | `PhanMinhNguyetAnh` | **Đang hoạt động** | Python 3.12, role `LabRole`. Xử lý `POST /staff/login` và làm API Gateway Lambda Token Authorizer (`Authorization: Bearer <token>`), triển khai 25/12 (`evidence/Week3/Lambda/03_functions_pqs_staff_authorizer.jpg`). |
| 9 | API Gateway REST API | `pqs-rest-api` (ID `414ygqbd1a`, stage `prod`) | `us-east-1` | `PatientQueueSystem` | `PhanMinhNguyetAnh` | **Đang hoạt động** | URL `https://414ygqbd1a.execute-api.us-east-1.amazonaws.com/prod`; gắn `pqs-StaffAuthorizer` cho 4 route nhân viên; đã gỡ `StaffApiKey`/`StaffUsagePlan` thừa. |
| 10 | API Gateway WebSocket API | `pqs-ws-api` (ID `08zltz3wki`, stage `prod`) | `us-east-1` | `PatientQueueSystem` | `NguyenBaoNgan` | **Đang hoạt động** | URL `wss://08zltz3wki.execute-api.us-east-1.amazonaws.com/prod`; route `$connect` và `$disconnect`. |
| 11 | Amazon SNS Topic | `pqs-notify` (`arn:aws:sns:us-east-1:040942503357:pqs-notify`) | `us-east-1` | `PatientQueueSystem` | `NguyenBaoNgan` | **Đang hoạt động** | Gửi Email thông báo sắp đến lượt (hỗ trợ Filter Policy theo `ticketId`). SMS chạy `SMS_MODE=test` do Learner Lab chặn `PinpointSmsVoiceV2`. |
| 12 | CloudWatch Alarms (4) | `pqs-rest-api-5xx`, `pqs-lambda-errors`, `pqs-lambda-throttles`, `pqs-sns-publish-failed` | `us-east-1` | `PatientQueueSystem` | `NguyenBaoNgan` | **Đang hoạt động (`OK`)** | Triển khai 23/12, kiểm chứng `OK` (`evidence/Week3/CloudWatch/01_cloudshell_4alarms_ok_dashboard.jpg`). |
| 13 | CloudWatch Dashboard | `pqs-dashboard` | `us-east-1` | *(CloudWatch Dashboard không hỗ trợ resource tags trên CloudFormation)* | `NguyenBaoNgan` | **Đang hoạt động** | 7 widget giám sát Lambda, REST API, WebSocket, metric EMF `PatientQueue` và Logs Insights (`evidence/Week3/CloudWatch/02_pqs_dashboard_console.jpg`). |
| 14 | CloudWatch Log Groups (7) | `/aws/lambda/pqs-CreateTicket`, `pqs-GetQueue`, `pqs-GetTicket`, `pqs-CallNext`, `pqs-StaffAuthorizer`, `pqs-WebSocketConnect`, `pqs-WebSocketDisconnect` | `us-east-1` | *(Lambda tự tạo)* | – | **Đang hoạt động** | Đặt log retention 14 ngày qua `deploy.sh` để tiết kiệm chi phí lưu trữ. |

## 2. Tài nguyên có sẵn của Learner Lab (chỉ kiểm tra, không thuộc dự án)

| Loại | Tên / ID | Ghi chú | Minh chứng |
|---|---|---|---|
| IAM Role | `LabRole` | ARN `arn:aws:iam::040942503357:role/LabRole` – execution role dùng chung cho cả 7 Lambda (không tạo IAM user/role mới) | `evidence/Week1/IAM/` |
| Instance profile | `LabInstanceProfile` | Có sẵn của Lab; dự án không dùng EC2 | `evidence/Week1/week1_output_20261209_1123.txt` |
| VPC | Default VPC `vpc-0086653603a1bb696` | CIDR `172.31.0.0/16`, 6 subnet mặc định. Dự án Serverless không đặt Lambda trong VPC riêng để tránh tốn NAT Gateway | `evidence/Week1/VPC/` |

## 3. Tài nguyên đã xóa (sau khi hoàn tất demo ngày 28/12/2026)

| Loại | Tên / ID | Ngày xóa | Người xóa | Minh chứng |
|---|---|---|---|---|
| `StaffApiKey` / `StaffUsagePlan` | `pqs-staff-key` (đợt thử 23/12) | 25/12/2026 | Nhóm (qua CloudFormation update) | `evidence/Week3/Testing/deploy_output_auth_20261225_0304.txt` |
| CloudFormation Stack `pqs-week2` | Toàn bộ 7 Lambda, 3 bảng DynamoDB, REST/WS API, SNS `pqs-notify`, 4 CloudWatch Alarms, `pqs-dashboard` | 28/12/2026 22:50 | Nhóm (qua CloudShell `delete-stack`) | `evidence/Week4/13_cleanup_delete_stack_s3_part1_20261228.jpg` |
| Amazon S3 Bucket | `pqs-web-040942503357-us-east-1` (đã xóa `web/`, `deploy/` và `s3 rb --force`) | 28/12/2026 22:50 | Nhóm (qua CloudShell `s3 rm` & `s3 rb`) | `evidence/Week4/14_cleanup_remove_bucket_complete_20261228.jpg` |
