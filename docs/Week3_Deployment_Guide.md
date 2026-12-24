# Hướng dẫn Triển khai và Kiểm tra Sau Deploy – Week 3 (AWS Learner Lab)

Dùng lại stack `pqs-week2` và bucket S3 Week 1 (`pqs-web-040942503357-us-east-1`), **không tạo IAM User/Role mới** (dùng `LabRole`), **giữ bucket S3 riêng tư**, **không bật CloudFront OAC** và **không làm mất dữ liệu DynamoDB**.

## 1. Tóm tắt thay đổi hạ tầng bản Week 3 hoàn thiện

| Thành phần | Nội dung triển khai | Lưu ý an toàn |
|---|---|---|
| Lambda `pqs-StaffAuthorizer` (mới) | Xử lý `POST /staff/login` và làm **API Gateway Lambda Token Authorizer** (`Authorization: Bearer <token>`) bảo vệ 4 route nhân viên | Dùng `LabRole`, mật khẩu truyền qua biến môi trường (`NoEcho: true`), không lưu trong Git |
| API Gateway REST (`pqs-rest-api`) | Gắn `staff_auth` cho `call-next`, `PATCH /queues/{id}`, `statistics`, `GET /queues/{id}/tickets`; gỡ bỏ `StaffApiKey`/`StaffUsagePlan` thừa; thu hẹp CORS bằng `AllowedOrigin` | Route người bệnh (`GET /queues`, `GET /queues/{id}`, `POST /tickets`, `GET /tickets/{id}?code=...`) vẫn công khai |
| Lambda nghiệp vụ (6 function) | Thêm `accessCode` 6 ký tự, `recall`/`finish`/`PATCH isOpen`, SNS Filter Policy & SMS (`SMS_MODE=test`), log JSON có `requestId`, metric EMF (`TicketsIssued`, `CallsMade`, `WaitingCount`...) | Không đổi tên bảng DynamoDB, không mất dữ liệu cũ |
| CloudWatch | Giữ 4 Alarm (đủ tag `Project`/`Owner`) + Dashboard `pqs-dashboard` (bổ sung `pqs-StaffAuthorizer`, `CallsMade`, `WaitingCount`) + log retention 14 ngày | Nằm trong Free Tier |

## 2. Các bước triển khai trên AWS CloudShell

1. Mở AWS Academy Learner Lab → **Start Lab** → **AWS** → kiểm tra Region **N. Virginia (`us-east-1`)**.
2. Mở **CloudShell**, vào thư mục dự án và cập nhật code mới nhất:
   ```bash
   cd ~/Patient-Queue-Number_24110004_24110034
   git pull
   ```
3. Đặt các biến môi trường (tuyệt đối **không commit mật khẩu hay email vào Git**) và chạy `deploy.sh`:
   ```bash
   export ALLOWED_ORIGIN="http://localhost:8080"
   export STAFF_USERNAME="staff"
   export STAFF_PASSWORD="dat-mat-khau-manh-tai-day"
   export NOTIFY_EMAIL="email-thu-nghiem-cua-nhom@example.com"   # tùy chọn
   export SMS_MODE="test"                                        # Learner Lab chặn PinpointSmsVoiceV2
   bash aws/deployment-scripts/deploy.sh 2>&1 | tee deploy_output_w3_$(date +%Y%m%d_%H%M).txt
   ```
4. Đợi ~10–15 giây để API Gateway cập nhật stage `prod`.

## 3. Kiểm tra tự động sau deploy (CloudShell)

```bash
export STAFF_USERNAME="staff"
export STAFF_PASSWORD="mat-khau-vua-dat-o-buoc-2"
bash tests/run-aws-tests.sh 2>&1 | tee test_output_w3_$(date +%Y%m%d_%H%M).txt
```

Tiêu chí đạt:
- `W3-LOGIN`: mật khẩu sai trả `401`, mật khẩu đúng trả `200` (không in token ra màn hình).
- `W3-AUTH`: cả 4 route nhân viên không có `Authorization: Bearer ...` đều bị chặn `401`/`403`.
- `TC05`: phiếu mới có `accessCode`; tra cứu thiếu `?code=` trả `403`, đúng `?code=` trả `200`.
- `TC06b` & `TC08a`: có `Bearer token` trả `200`.
- `TC03`: 20/20 request đồng thời trả `201`, `So bi trung: 0`.
- `W3-CW`: đủ 4 Alarm `OK` và Dashboard `pqs-dashboard`.

## 4. Chạy giao diện & kiểm tra CloudWatch Console

1. Trên máy cá nhân chạy:
   ```bash
   cd frontend
   python -m http.server 8080
   ```
2. Kiểm tra lần lượt:
   - Trang chủ `http://localhost:8080/` (chỉ hiện **Lấy số khám** và **Màn hình gọi số**).
   - Kiosk `http://localhost:8080/patient/kiosk.html` (lấy số → xem `accessCode` 6 ký tự trên phiếu).
   - Tra cứu `http://localhost:8080/patient/ticket.html` (thử thiếu/sai `accessCode` → bị chặn `403`, nhập đúng → xem được).
   - Nhân viên `http://localhost:8080/staff/dashboard.html` (bắt buộc đăng nhập → gọi số, gọi lại, hoàn thành riêng, tạm dừng/mở lại, đăng xuất).
   - 2 màn hình TV khác phòng (`display/noi-tong-quat.html`, `display/nhi-khoa.html`) kiểm tra không nhận nhầm thông báo.
3. Mở **CloudWatch → Dashboards → `pqs-dashboard`** và **Logs Insights** (truy vấn theo `requestId`, `level`, `event`) để chụp minh chứng.
4. Cuối buổi chỉ cần bấm **End Lab** (không xóa stack `pqs-week2` hay bucket S3 khi chưa bảo vệ xong).
