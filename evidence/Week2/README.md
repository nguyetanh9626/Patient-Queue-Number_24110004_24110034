# Danh sách minh chứng Week 2

Cập nhật 18/12/2026: ✅ là ảnh đã có trong thư mục. Dòng ghi **[CHƯA CÓ MINH CHỨNG]** là ảnh dự kiến nhưng nhóm chưa chụp; báo cáo không dùng các ảnh này.

Mỗi ảnh phải thấy: **Account ID** (menu tài khoản góc phải Console), **Region** `us-east-1`, **ngày giờ** (đồng hồ Windows ở taskbar), tên dịch vụ và trạng thái/kết quả. Không cắt, không chỉnh sửa ảnh. Lưu đúng thư mục, đúng tên file để báo cáo và `tests/test-results.md` trỏ tới.

Output CLI: lưu file `deploy_output_*.txt` (từ `deploy.sh`) và `test_output_*.txt` (từ `tests/run-aws-tests.sh`) vào `evidence/Week2/`. Mở ra xem lại trước khi commit: không được có email cá nhân, key hay token.

| Thư mục | File ảnh | Chụp ở đâu |
|---|---|---|
| `CloudFormation/` | `01b_deploy_error_oac_access_denied.png` ✅ | Lần deploy đầu lỗi: Learner Lab chặn `cloudfront:CreateOriginAccessControl` |
| | `02_deploy_success_outputs.png` ✅ | Deploy lần 2 (`ENABLE_CLOUDFRONT=false`) thành công, mục 7. KET QUA |
| | `01_stack_complete.png` | CloudFormation → Stacks → `pqs-week2`, trạng thái `CREATE_COMPLETE`/`UPDATE_COMPLETE` **[CHƯA CÓ MINH CHỨNG]** |
| | `02_stack_outputs.png` | Tab Outputs (RestApiUrl, WebSocketUrl, TopicArn) **[CHƯA CÓ MINH CHỨNG]** |
| `S3/` | `00_cloudfront_oai_access_denied.png` ✅ | Thử tạo OAI bị Learner Lab chặn |
| | `01_s3_web_objects.png` ✅ | S3 → bucket `pqs-web-…` → thư mục `web/` (các file html) |
| | `02_website_kiosk.png` | Trình duyệt mở `http://localhost:8080/kiosk.html` (gọi API thật), đã lấy được số **[CHƯA CÓ MINH CHỨNG]** |
| | `03_s3_direct_access_denied.png` ✅ | Trình duyệt mở URL S3 trực tiếp → `AccessDenied` (bucket vẫn riêng tư) |
| | `04_kiosk_wait_estimate.png` ✅ | Kiosk hiển thị số người chờ + thời gian chờ dự kiến |
| | (dùng chung `API_Gateway_WebSocket/07_staff_call_and_ticket_live_NTQ-007.png`) ✅ | `ticket.html` sau khi nhân viên gọi số (thời gian chờ đã giảm) |
| `DynamoDB/` | `01_tables.png` ✅ | DynamoDB → Tables: `pqs-Queues`, `pqs-Tickets`, `pqs-Connections` (Active, On-demand) |
| | `02_ticket_items.png` ✅ | `pqs-Tickets` → Explore items, thấy WAITING/CALLED/COMPLETED |
| | `03_queue_counter.png` ✅ | `pqs-Queues` → item `noi-tong-quat` (lastIssued, currentNumber) |
| | `04_atomic_counter_test.png` ✅ | CloudShell sau mục TC03 của `run-aws-tests.sh` (`So bi trung: 0`) |
| `Lambda/` | `01_functions_list.png` ✅ | Lambda → Functions, lọc `pqs-` (6 function, runtime Python 3.12) |
| | `01b_labrole.png` | Một function → Configuration → Permissions: execution role `LabRole` **[CHƯA CÓ MINH CHỨNG]** |
| | `02_createticket_test.png` ✅ | `pqs-CreateTicket` → Test với `backend/test-events/create-ticket.json` → Succeeded |
| | `03_callnext_test.png` | `pqs-CallNext` → Test với `call-next.json` **[CHƯA CÓ MINH CHỨNG]** |
| | `04_cloudwatch_log.png` | CloudWatch → Log groups → `/aws/lambda/pqs-CallNext` (dòng “Gọi NTQ-…”) **[CHƯA CÓ MINH CHỨNG]** |
| `API_Gateway_REST/` | `01_resources.png` ✅ | API Gateway → `pqs-rest-api` → Resources (đủ 6 route) |
| | `02_post_ticket_curl.png` | CloudShell: kết quả TC05 (`HTTP 201`) **[CHƯA CÓ MINH CHỨNG]** |
| | `03_test_invalid_input_callnext.png` ✅ | CloudShell: TC06 (phiếu, thống kê), TC04b (dữ liệu sai), TC08a (call-next), TC03 lần 1 lỗi script |
| | `04_api_test_console.png` | (tùy chọn) Nút Test trong API Gateway cho `GET /queues/{queueId}` **[CHƯA CÓ MINH CHỨNG]** |
| `API_Gateway_WebSocket/` | `01_routes.png` | API Gateway → `pqs-ws-api` → Routes (`$connect`, `$disconnect`) và Stage `prod` **[CHƯA CÓ MINH CHỨNG]** |
| | `02_display_connected_before_call.png` ✅ | `display.html` hiện “Đã kết nối thời gian thực”, trước khi gọi (NTQ-004) |
| | `09_connections_before_close_2_items.png` ✅ | `pqs-Connections` có 2 kết nối khi đang mở 2 tab |
| | `05_staff_call_sent_1_screen.png` ✅ | Trang staff: “Đã gọi số NTQ-005 · gửi tới 1 màn hình” |
| | `06_display_after_call_NTQ-005.png` ✅ | Màn hình gọi số sau khi gọi (NTQ-005); cần thêm 1 lần chạy lại có đối chiếu giờ |
| | `07_staff_call_and_ticket_live_NTQ-007.png` ✅ | Trang staff + trang phiếu NTQ-008 cạnh nhau: “gửi tới 2 màn hình”, trang phiếu tự cập nhật |
| | `08_queue_isolation_nhi_unchanged.png` ✅ | TC08b: gọi số Nội tổng quát, màn hình Nhi không đổi |
| | `10_connections_after_close_1_item.png` ✅ | `pqs-Connections` sau khi đóng tab: còn 1 item (`noi-tong-quat`) |
| `SNS/` | `01_topic.png` | SNS → Topics → `pqs-notify` **[CHƯA CÓ MINH CHỨNG]** |
| | `02_subscription_confirmed.png` ✅ | Subscriptions: email, trạng thái **Confirmed** (che địa chỉ email bằng cách chụp cột khác nếu cần – không chỉnh ảnh) |
| | `03_email_received.png` ✅ | Hộp thư nhận email “Sắp đến lượt: NTQ-…” |
| `Tags/` | `01_tag_filter_week2.png` | CloudShell: `aws resourcegroupstaggingapi get-resources --tag-filters Key=Project,Values=PatientQueueSystem` **[CHƯA CÓ MINH CHỨNG]** |
| `UI_18-12/` | `01_home.png` ✅ | Trang chủ giao diện mới (03:02 18/12) |
| | `02_kiosk_hinh_thuc_kham.png` ✅ | Kiosk bước 1 (03:03) |
| | `03_kiosk_chon_chuyen_khoa.png` ✅ | Kiosk bước 2: 3 chuyên khoa, số người chờ, thời gian chờ (03:03) |
| | `04_kiosk_phieu_TMH-022.png` ✅ | Lấy số thành công TMH-022 (03:03) |
| | `05_tra_cuu_phieu_TMH-022.png` ✅ | Tra cứu phiếu `tai-mui-hong-22` |
| | `06_staff_quan_ly_hang_doi.png` ✅ | Trang nhân viên, Quản lý hàng đợi Tai Mũi Họng (03:04) |
| | màn hình gọi số mới | **[CHƯA CÓ MINH CHỨNG]** |
