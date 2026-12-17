# Phụ lục Week 2 – Nhật ký công việc, khai báo AI, phân công

## Phụ lục A – Nhật ký công việc hằng tuần

**Tuần: 2 (từ 12/12 đến 18/12/2026)** · **Sinh viên: Phan Minh Nguyệt Anh – 24110004**

| Ngày | Công việc đã thực hiện | Số giờ | Dịch vụ / tài nguyên AWS | Minh chứng (đường dẫn / tệp) | Vấn đề và cách giải quyết |
|---|---|---|---|---|---|
| 16/12 | Viết bản giao diện đầu tiên: index.html, kiosk.html, staff.html, display.html, ticket.html, dùng chung assets/api.js và style.css | [NHÓM BỔ SUNG] | S3 (nơi lưu web) | frontend/ (bản 16/12 trong s3://pqs-web-040942503357-us-east-1/web/); evidence/Week2/S3/04_kiosk_wait_estimate.png | Số trên phiếu và trên màn hình bị xuống dòng → thêm white-space: nowrap, chỉnh cỡ chữ. Danh sách số chờ tràn khung → đổi sang flex-wrap |
| 16/12 | Chạy deploy.sh trên CloudShell để tạo stack pqs-week2 (DynamoDB, 6 Lambda, REST API, WebSocket API, SNS) và upload web vào S3 | [NHÓM BỔ SUNG] | CloudFormation pqs-week2, S3 pqs-web-040942503357-us-east-1, CloudFront (thử) | evidence/Week2/CloudFormation/01b_deploy_error_oac_access_denied.png, 02_deploy_success_outputs.png; evidence/Week2/deploy_output_20261216_0639.txt, deploy_output_nocf_20261216_0652.txt; evidence/Week2/S3/00_cloudfront_oai_access_denied.png | Lần 1 (13:39) lỗi: Learner Lab không cho cloudfront:CreateOriginAccessControl, stack rollback → xóa stack, deploy lại với ENABLE_CLOUDFRONT=false, xong 13:54. Thử OAI cũng bị chặn → giữ bucket riêng tư, chạy giao diện trên máy |
| 16/12 | Viết phần REST API trong template: 6 route, CORS, giới hạn 20 request/giây | [NHÓM BỔ SUNG] | API Gateway REST pqs-rest-api (stage prod) | backend/template.yaml; evidence/Week2/API_Gateway_REST/01_resources.png | – |
| 16/12 | Viết Lambda lấy số, xem hàng đợi, xem phiếu (pqs-CreateTicket, pqs-GetQueue, pqs-GetTicket) | [NHÓM BỔ SUNG] | Lambda (Python 3.12, LabRole) | backend/lambda/create_ticket.py, get_queue.py, get_ticket.py; evidence/Week2/Lambda/01_functions_list.png | Khi Claude Code chạy test trên máy (moto), TransactWriteItems lỗi "unhashable type: 'dict'" vì giá trị bị chuyển kiểu 2 lần → truyền giá trị Python thường |
| 16/12 | Chạy tests/run-aws-tests.sh trên CloudShell: TC03 (20 request đồng thời), TC04b, TC05, TC05b, TC06 | [NHÓM BỔ SUNG] | API Gateway REST, Lambda, DynamoDB | evidence/Week2/test_output_20261216_0711.txt; evidence/Week2/DynamoDB/04_atomic_counter_test.png; evidence/Week2/API_Gateway_REST/03_test_invalid_input_callnext.png | TC03 lần đầu 20/20 trả 400 do xargs -I{} thay cả {} trong body JSON → đổi thành -I@. Sửa bằng sed dán vào CloudShell không được (ký tự bị đổi) → upload file đã sửa. Lệnh có / tee bị ngắt dòng khi dán → dán trên 1 dòng. Lần chạy 14:11 đạt |
| 16/12 | Chạy giao diện trên máy với API thật, sửa lỗi không tải được danh sách phòng khám | [NHÓM BỔ SUNG] | API Gateway REST | frontend/assets/api.js; tests/test-results.md mục 3 | Kiosk báo "Failed to fetch": request GET gửi Content-Type nên trình duyệt gửi preflight OPTIONS, route GET không có OPTIONS → 403. Sửa api.js chỉ gửi Content-Type khi có body. Có 2 server cùng chạy cổng 8080 và trình duyệt giữ file cũ → tắt bớt 1 server, thêm ?v=2 vào link |
| 16/12 | Kiểm thử WebSocket và giao diện: TC07, TC08, TC08b, TC08c, TC10 (làm chung cả nhóm) | [NHÓM BỔ SUNG] | API Gateway WebSocket pqs-ws-api, Lambda, DynamoDB pqs-Connections | evidence/Week2/API_Gateway_WebSocket/02, 05, 06, 07, 08, 09, 10; evidence/Week2/S3/04_kiosk_wait_estimate.png | Ảnh màn hình gọi số lần đầu có giờ cập nhật 14:54:26 trong khi gọi số lúc 14:51 → chạy lại lúc 15:02, đặt trang nhân viên và trang phiếu cạnh nhau |
| 17/12, 18/12 | Chụp minh chứng S3 và Lambda: thư mục web/, truy cập S3 trực tiếp, danh sách Lambda, Test pqs-CreateTicket | [NHÓM BỔ SUNG] | S3, Lambda | evidence/Week2/S3/01_s3_web_objects.png (17/12 11:49), 03_s3_direct_access_denied.png (18/12 00:12); evidence/Week2/Lambda/01_functions_list.png (18/12 00:02), 02_createticket_test.png (18/12 00:05) | Lambda Console đổi thành mục "Event Functions" nên lúc đầu không thấy function → vào Event Functions. Ảnh S3 tuần 1 chỉ có danh sách bucket → tuần 2 chụp bên trong thư mục web/ |
| 18/12 | Tách giao diện thành 3 khu vực (patient/, staff/, display/) và nâng cấp chức năng; xem kết quả kiểm thử Playwright với API thật | [NHÓM BỔ SUNG] | Gọi API Gateway REST + WebSocket (backend không đổi) | frontend/patient, staff, display; tests/test-results.md mục 4, 5; docs/Frontend_Upgrade_Report.md; ảnh giao diện mới: [CHƯA CÓ MINH CHỨNG] | Code và kiểm thử do Claude Code thực hiện theo yêu cầu của nhóm. Lỗi tìm thấy khi kiểm thử: dashboard lỗi khi mở thẳng mục Quản lý hàng đợi, thông báo bị lặp, thời gian chờ trung bình ra 35 giờ do tính cả phiếu hôm trước → đã sửa |
| 16/12–18/12 | Cập nhật README, docs/Week2_Report.md, worklog Week 2 (làm chung cả nhóm) | [NHÓM BỔ SUNG] | – | README.md; docs/Week2_Report.md; report/Week2/; worklog/Worklog_Week2.xlsx | – |
| **Tổng** |  | **[NHÓM BỔ SUNG]** |  |  |  |

Ngày lấy theo giờ trên minh chứng và nhật ký phiên Claude Code. Số giờ lấy từ `worklog/Worklog_Week2.xlsx` sau khi nhóm điền. Dòng ghi "làm chung cả nhóm" là việc hai người cùng làm; mỗi người ghi số giờ mình thực sự làm.

## Phụ lục A – Nhật ký công việc hằng tuần

**Tuần: 2 (từ 12/12 đến 18/12/2026)** · **Sinh viên: Nguyễn Bảo Ngân – 24110034**

| Ngày | Công việc đã thực hiện | Số giờ | Dịch vụ / tài nguyên AWS | Minh chứng (đường dẫn / tệp) | Vấn đề và cách giải quyết |
|---|---|---|---|---|---|
| 16/12 | Thiết kế 3 bảng DynamoDB (khóa, GSI queueId-index, TTL) và dữ liệu mẫu 3 phòng khám | [NHÓM BỔ SUNG] | DynamoDB pqs-Queues, pqs-Tickets, pqs-Connections | database/dynamodb-design.md, database/sample-data.json; evidence/Week2/DynamoDB/01_tables.png | – |
| 16/12 | Atomic counter (ADD lastIssued :1) và chống tạo trùng phiếu khi gửi lại cùng requestId | [NHÓM BỔ SUNG] | DynamoDB pqs-Queues, pqs-Tickets | backend/lambda/create_ticket.py; evidence/Week2/DynamoDB/04_atomic_counter_test.png | Test trên máy (moto) không kiểm tra được đồng thời thật → kiểm thử trên AWS bằng 20 request song song (TC03, 16/12 14:11) |
| 16/12 | Lambda gọi số và cập nhật trạng thái (pqs-CallNext): hoàn thành/bỏ qua, transaction chống 2 người gọi trùng | [NHÓM BỔ SUNG] | Lambda pqs-CallNext, DynamoDB pqs-Tickets | backend/lambda/call_next.py; evidence/Week2/API_Gateway_WebSocket/05_staff_call_sent_1_screen.png | – |
| 16/12 | WebSocket API (pqs-ws-api), kiểm tra kết nối và cập nhật số: TC07, TC08, TC08b, TC08c (làm chung cả nhóm) | [NHÓM BỔ SUNG] | API Gateway WebSocket, Lambda pqs-WebSocketConnect/Disconnect, DynamoDB pqs-Connections | evidence/Week2/API_Gateway_WebSocket/02, 05, 06, 07, 08, 09, 10 | Ảnh lần đầu chưa chứng minh được màn hình đổi ngay khi gọi số → chạy lại 15:02 với 2 trang đặt cạnh nhau |
| 16/12 | SNS topic pqs-notify: xác nhận email subscription, kiểm tra email "Sắp đến lượt" (TC09) | [NHÓM BỔ SUNG] | SNS pqs-notify (email subscription) | evidence/Week2/SNS/02_subscription_confirmed.png, 03_email_received.png | – |
| 16/12 | Kiểm tra dữ liệu lưu trong DynamoDB và chụp minh chứng (TC02) | [NHÓM BỔ SUNG] | DynamoDB | evidence/Week2/DynamoDB/01_tables.png, 02_ticket_items.png, 03_queue_counter.png (15:13–15:14) | – |
| 16/12–18/12 | Cập nhật README, docs/Week2_Report.md, worklog Week 2 (làm chung cả nhóm) | [NHÓM BỔ SUNG] | – | README.md; docs/Week2_Report.md; report/Week2/; worklog/Worklog_Week2.xlsx | – |
| **Tổng** |  | **[NHÓM BỔ SUNG]** |  |  |  |

Ngày lấy theo giờ trên minh chứng và nhật ký phiên Claude Code. Số giờ lấy từ `worklog/Worklog_Week2.xlsx` sau khi nhóm điền. Dòng ghi "làm chung cả nhóm" là việc hai người cùng làm; mỗi người ghi số giờ mình thực sự làm.

## Phụ lục B – Bản khai sử dụng AI

Công cụ AI nhóm đã dùng trong Week 2: **Claude Code** (Anthropic), chạy trong VS Code. Nhóm không ghi ChatGPT hay công cụ khác vì không có ghi nhận sử dụng; nếu có thì nhóm bổ sung.

| Phần công việc | Công cụ AI | Nhóm đã yêu cầu / sử dụng AI để làm gì | Nhóm đã kiểm tra và điều chỉnh kết quả như thế nào |
|---|---|---|---|
| Code Lambda `backend/lambda/*.py` (6 function) | Claude Code | Viết bản nháp: cấp số bằng atomic counter, chống tạo trùng khi gửi lại `requestId`, transaction khi gọi số, gửi WebSocket, gửi SNS | Chạy 7 test trên máy, sau đó kiểm thử trên AWS các ca TC02–TC10 (`tests/test-results.md`). Nhóm yêu cầu giữ nguyên backend sau khi đã deploy, Claude Code gỡ phần sửa thêm và so khớp lại với gói đã deploy |
| Template `backend/template.yaml`, script `aws/deployment-scripts/deploy.sh` | Claude Code | Viết template CloudFormation và script triển khai một lệnh trên CloudShell | Nguyệt Anh chạy script trên CloudShell ngày 16/12. Lần 1 lỗi do Learner Lab chặn CloudFront OAC; nhóm chọn cách giữ bucket riêng tư thay vì mở công khai, rồi deploy lại. Kiểm tra tài nguyên trên Console và chụp ảnh |
| Giao diện bản đầu (16/12) | Claude Code | Viết HTML/CSS/JS cho kiosk, trang nhân viên, màn hình gọi số, trang phiếu | Nhóm mở trên trình duyệt với API thật, phát hiện lỗi "Failed to fetch" (CORS) và lỗi số bị xuống dòng, yêu cầu sửa rồi kiểm tra lại |
| Giao diện 3 khu vực và nâng cấp (18/12) | Claude Code | Viết lại giao diện theo yêu cầu của nhóm và chạy kiểm thử tự động bằng Playwright với API thật | Nhóm đặt các điều kiện: không sửa backend, không làm trang đăng nhập giả, nút chưa có API phải khóa, email riêng từng người để sang Week 3. Kết quả Playwright do AI chạy, ghi trong `tests/test-results.md` mục 4–5. [NHÓM BỔ SUNG: tự bấm thử in phiếu và chụp ảnh giao diện mới] |
| Kiểm thử `tests/` | Claude Code | Viết test trên máy (moto), script `tests/run-aws-tests.sh`, kịch bản `tests/test-cases.md` | Nhóm chạy script trên CloudShell; gặp lỗi `xargs -I{}` làm hỏng body JSON, sửa thành `-I@` và chạy lại đạt |
| Lưu ảnh minh chứng | Claude Code | Đổi tên và chép ảnh vào `evidence/Week2/<dịch vụ>/` | Ảnh do nhóm tự chụp trên tài khoản `040942503357`; không cắt, không chỉnh sửa |
| Tài liệu Week 2 (README, `docs/Week2_Report.md`, `docs/API_Contract.md`, báo cáo Word, khung worklog, phụ lục) | Claude Code | Viết bản nháp và rà soát cho thống nhất với minh chứng | Nhóm đọc lại, đối chiếu với ảnh và file output. [NHÓM BỔ SUNG: phần nhóm đã tự sửa; số giờ, ngày làm trong worklog] |

Sinh viên tự thực hiện: đăng nhập Learner Lab, chạy `deploy.sh` và `run-aws-tests.sh` trên CloudShell, xác nhận email SNS, mở giao diện và thử lấy số, gọi số, chụp ảnh minh chứng, chọn phương án khi CloudFront bị chặn, xử lý lỗi khi dán lệnh vào CloudShell.

### Phân công đóng góp của nhóm

| Sinh viên | Trách nhiệm chính | Đóng góp cụ thể Week 2 | Tổng số giờ Week 2 | Chữ ký |
|---|---|---|---|---|
| Phan Minh Nguyệt Anh<br>24110004 | Giao diện và API | Giao diện lấy số, màn hình gọi số; REST API; Lambda lấy số, xem hàng đợi, xem phiếu; chạy `deploy.sh` và các kiểm thử trên tài khoản `040942503357`; xử lý lỗi CloudFront, CORS, script test; minh chứng S3, REST API, Lambda | [NHÓM BỔ SUNG] |  |
| Nguyễn Bảo Ngân<br>24110034 | Dữ liệu và thông báo | Thiết kế bảng DynamoDB, atomic counter; Lambda gọi số; WebSocket API; SNS; minh chứng DynamoDB, WebSocket, SNS | [NHÓM BỔ SUNG] |  |

Chúng tôi cam kết rằng dự án này là sản phẩm do chính chúng tôi thực hiện trong tài khoản AWS Learner Lab của nhóm và mọi hỗ trợ từ AI cũng như các nguồn bên ngoài đều đã được khai báo ở trên.
