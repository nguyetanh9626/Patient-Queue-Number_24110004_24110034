# Checklist Nghiệm thu Phase 1 – Patient Queue System

Chỉ đánh dấu **Đạt** khi đã có căn cứ kiểm chứng thực tế. Những mục nhóm cần bổ sung trước buổi bảo vệ được ghi rõ ở cột **Việc cần làm thêm**.

| STT | Tiêu chí nghiệm thu | Trạng thái | Căn cứ thực tế hiện có | Việc cần làm thêm (nếu có) |
|---|---|---|---|---|
| 1 | Các dịch vụ AWS bắt buộc đã được tích hợp (S3, API Gateway REST/WS, Lambda, DynamoDB, SNS, CloudWatch, CloudFormation) | **Đạt** | Đã triển khai trên tài khoản `040942503357` (`us-east-1`), stack `pqs-week2`; liệt kê tại `aws/resource_inventory.md` và `evidence/Week3/`. | Không |
| 2 | Website hoạt động và kết nối Backend AWS thật | **Đạt** | Chạy `python -m http.server 8080` nối API thật (`414ygqbd1a`, `08zltz3wki`); S3 giữ Block Public Access 4/4, giải thích rõ giới hạn CloudFront OAC trong `docs/Week4_Report.md`. | Chạy `deploy.sh` 1 lần cuối nếu muốn đồng bộ bản web mới lên `s3://.../web/` |
| 3 | Bệnh nhân lấy được số thứ tự | **Đạt** | `W3-TC01` PASS trên AWS (`NTQ-033`, `NTQ-046`, `TMH-084`...), có `accessCode` 6 ký tự. | Không |
| 4 | DynamoDB lưu dữ liệu chính xác | **Đạt** | 3 bảng `pqs-Queues`, `pqs-Tickets`, `pqs-Connections` hoạt động ổn định (`evidence/Week2/DynamoDB/`, `evidence/Week3/DynamoDB/`). | Không |
| 5 | Không cấp trùng số khi lấy số đồng thời | **Đạt** | `W3-TC02` (20 request, 10 song song): `HTTP 201: 20/20`, `So bi trung: 0` (`evidence/Week3/Testing/test_output_w3_20261223_0947.txt`). | Không |
| 6 | Nhân viên quản lý được hàng đợi (gọi số, bỏ qua, gọi lại, hoàn thành, tạm dừng, gọi lại phiếu bỏ qua ≤ 10 lượt) | **Đạt** | `W3-TC07`, `W4-TC02`, `W4-TC04` PASS trên AWS (`evidence/Week4/03..05`: hiển thị 84/84 phiếu, gọi lại `TMH-009` trễ 4 lượt thành công, nút kế tiếp giữ đúng `TMH-014`). | Không |
| 7 | Người không có quyền không thể gọi API quản lý | **Đạt** | `W3-TC04..TC06` PASS trên AWS (25/12): 4/4 route nhân viên không có Bearer token bị `pqs-StaffAuthorizer` chặn `401 Unauthorized`; đăng nhập sai trả `401`. | Không |
| 8 | WebSocket cập nhật thời gian thực & cô lập phòng khám | **Đạt** | `W3-TC08`, `W3-TC09`, `W4-TC07` PASS trên AWS (25/12 & 27/12): 2 TV cô lập phòng khám; `NTQ-078` tự chuyển `Sắp đến lượt` → `Đang được gọi / đang khám` (`evidence/Week4/07_ticket_NTQ-078_status_called_live_20261227.png`). | Không |
| 9 | SNS Email hoạt động (và ghi nhận trung thực giới hạn SNS SMS) | **Đạt** | `W3-TC10`, `W4-TC01` PASS trên AWS: Email Filter Policy nhận thật (`NTQ-028`, `NHI-012`, `NTQ-046` và tái dùng email gốc `NTQ-078` trong `evidence/Week4/02`, `06`). SNS SMS bị chặn `PinpointSmsVoiceV2` đã có ảnh minh chứng và ghi rõ. | Không |
| 10 | Có thống kê số bệnh nhân và thời gian chờ | **Đạt** | API `GET /queues/{id}/statistics`, ước tính thời gian chờ trên Kiosk/Ticket và bảng thống kê theo phòng/ca trên Dashboard (`evidence/Week3/Frontend/03_staff_login_200_dashboard.png`). | Không |
| 11 | CloudWatch theo dõi hoạt động hệ thống (Logs, Dashboard, Alarms) | **Đạt** | `W4-TC06` PASS trên AWS (27/12): Dashboard `pqs-dashboard` hiển thị đủ **7 Lambda**, **4 Alarm `OK`**, log retention 14 ngày (`evidence/Week4/08`, `09`). | Không |
| 12 | Có CloudFormation / IaC và Tags chuẩn | **Đạt** | Đã đồng bộ `deploy.sh` trên CloudShell ngày 27/12 (`evidence/Week4/01_deploy_w4_sync_tags_20261227.jpg`), stack `pqs-week2` không mất dữ liệu, đủ tag `Project=PatientQueueSystem` & `Owner`. | Không |
| 13 | Có Sơ đồ kiến trúc v2, Báo cáo tổng kết (15–30 trang, 9 mục), Worklog (≥ 8h/tuần/người) và Theo dõi chi phí | **Đạt** | Đã có `PatientQueue_Architecture_v2.png`/`.drawio`, Final Report `P887_Final_Report.docx`, Worklog 4 tuần (`36,75` giờ/người), khai báo AI 4 tuần và chi phí thực tế (`$0.50 / $50.00`). | Bổ sung ảnh Proof of Cleanup (nếu xóa stack trước khi nộp) |
| 14 | Có kịch bản và video Demo (≤ 10 phút) | **Đạt** | Đã có kịch bản tại `docs/Week4_Demo_Script.md` và video Demo `P887_Demo_Video_24110004_24110034.mp4` trong thư mục nộp `P887_24110004_24110034/05_Demo_Video/`. | Không |
