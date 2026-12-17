# Kịch bản kiểm thử Week 2

Hai mức kiểm thử:

1. **Kiểm thử logic trên máy** – [test_lambda_local.py](test_lambda_local.py), giả lập DynamoDB bằng thư viện `moto`, không cần AWS. Dùng để bắt lỗi code trước khi deploy. **Không thay thế** kiểm thử trên AWS.
2. **Kiểm thử thật trên AWS Learner Lab** – bảng dưới. Mỗi ca cần ảnh/output có Account ID, Region, thời gian. Kết quả ghi vào [test-results.md](test-results.md).

Chuẩn bị: đã chạy `aws/deployment-scripts/deploy.sh`. Biến dùng trong lệnh: `API` = output `RestApiUrl`, `WS` = output `WebSocketUrl`, `WEB` = `http://localhost:8080` (giao diện chạy trên máy, xem README mục 7).

| STT | Thành phần | Mục đích | Dữ liệu đầu vào | Cách kiểm tra | Kết quả mong đợi | Ảnh minh chứng (đề xuất) |
|---|---|---|---|---|---|---|
| TC01 | S3 | Web được lưu trên S3, bucket vẫn riêng tư; giao diện chạy được | Console S3 thư mục `web/`; URL `https://<bucket>.s3.amazonaws.com/web/kiosk.html`; `http://localhost:8080/kiosk.html` | Xem Console; mở URL S3; chạy `python -m http.server 8080` trong `frontend/` | `web/` có 7 file; URL S3 báo `AccessDenied`; kiosk trên máy tải được danh sách phòng khám từ API thật | `S3/01_s3_web_objects.png`, `S3/02_website_kiosk.png`, `S3/03_s3_direct_access_denied.png` |
| TC02 | DynamoDB | Phiếu được lưu đúng | Lấy 1 số tại kiosk phòng Nội tổng quát | Console DynamoDB → `pqs-Tickets` → Explore items, lọc `queueId = noi-tong-quat` | Có item mới `status = WAITING`, `ticketNumber` đúng số trên phiếu; `pqs-Queues.lastIssued` tăng 1 | `DynamoDB/01_tables.png`, `DynamoDB/02_ticket_items.png`, `DynamoDB/03_queue_counter.png` |
| TC03 | Atomic Counter | Nhiều yêu cầu đồng thời không cấp trùng số | 20 request `POST /queues/tai-mui-hong/tickets`, 10 request song song | `bash tests/run-aws-tests.sh` (mục TC03) | Mọi request 201 nhận số khác nhau, `So bi trung: 0`; `lastIssued` tăng đúng bằng số request thành công | `DynamoDB/04_atomic_counter_test.png` + file output |
| TC04 | Lambda | Từng function chạy đúng | Test event trong `backend/test-events/*.json` | Console Lambda → function → Test với event tương ứng | `statusCode` 200/201, body JSON đúng; log trong CloudWatch không có lỗi | `Lambda/01_functions_list.png`, `Lambda/02_createticket_test.png`, `Lambda/03_callnext_test.png` |
| TC04b | Lambda / REST | Dữ liệu không hợp lệ bị từ chối | queueId sai, phòng không tồn tại, body không phải JSON, ticketId sai, action sai | `run-aws-tests.sh` mục TC04b | Lần lượt 400, 404, 400, 400, 400 với thông báo lỗi tiếng Việt | output test |
| TC05 | REST API | Lấy số qua API | `curl -X POST $API/queues/noi-tong-quat/tickets -d '{"notify":true}'` | `run-aws-tests.sh` mục TC05 | `201`, có `ticketNumber`, `displayNumber`, `peopleAhead`, `estimatedWaitMinutes` | `API_Gateway_REST/01_resources.png`, `API_Gateway_REST/02_post_ticket_curl.png` |
| TC05b | REST API | Retry không tạo phiếu thứ hai | Gửi 2 lần cùng `requestId` | `run-aws-tests.sh` mục TC05b | Lần 1 `201`, lần 2 `200` cùng `ticketId`, `duplicate: true` | output test |
| TC06 | REST API | Xem hàng đợi, phiếu, thống kê | `GET /queues`, `/queues/noi-tong-quat`, `/tickets/noi-tong-quat-1`, `/queues/noi-tong-quat/statistics` | `run-aws-tests.sh` mục TC06 | `200`, có danh sách số chờ, `waitingCount`, `byStatus` | `API_Gateway_REST/03_get_queue_curl.png` |
| TC07 | WebSocket | Màn hình kết nối được | Mở `WEB/display.html?queueId=noi-tong-quat` | Góc dưới trái màn hình; bảng `pqs-Connections` | Hiện “Đã kết nối thời gian thực” (chấm xanh); có item `connectionId` với `queueId = noi-tong-quat` | `API_Gateway_WebSocket/01_routes.png`, `API_Gateway_WebSocket/02_display_connected.png`, `API_Gateway_WebSocket/03_connections_table.png` |
| TC08 | WebSocket | Gọi số mới → màn hình tự cập nhật | Mở `display.html` và `staff.html` cạnh nhau; bấm “Gọi số tiếp theo” | Quan sát màn hình gọi số, **không bấm F5** | Số mới hiện ngay, nhấp nháy; danh sách chờ giảm 1. Trang nhân viên báo “gửi tới 1 màn hình” | `API_Gateway_WebSocket/04_before_call.png`, `05_after_call.png` |
| TC08b | WebSocket | Chỉ gửi đúng phòng khám | Mở thêm `display.html?queueId=nhi`; gọi số phòng Nội tổng quát | Quan sát màn hình Nhi | Màn hình Nhi **không** đổi | ảnh hai màn hình |
| TC08c | WebSocket | Dọn kết nối đã đóng | Đóng tab màn hình gọi số, gọi số tiếp | Bảng `pqs-Connections` | Item của tab đã đóng bị xóa (`$disconnect` hoặc lỗi 410 Gone) | `API_Gateway_WebSocket/06_connection_removed.png` |
| TC09 | SNS | Gửi được thông báo sắp đến lượt | Deploy với `NOTIFY_EMAIL`, xác nhận subscription; lấy 5 số, số thứ 5 tích “Nhận thông báo”; gọi số 2 lần | Hộp thư email thử nghiệm | Nhận email “Sắp đến lượt: NTQ-…”, nội dung có tên phòng khám, không có thông tin cá nhân; chỉ nhận 1 lần | `SNS/01_topic.png`, `SNS/02_subscription_confirmed.png`, `SNS/03_email_received.png` |
| TC10 | Thời gian chờ | Ước tính hợp lý và cập nhật | Phòng Nội tổng quát (10 phút/lượt, giả lập): có 5 người chờ, lấy thêm 1 số | Xem phiếu trên kiosk, rồi gọi 1 số và xem `ticket.html` | Kiosk: 5 người phía trước, “khoảng 50 phút”. Sau khi gọi 1 số: 4 người, “khoảng 40 phút”, trang phiếu tự cập nhật | `S3/04_kiosk_wait_estimate.png`, `S3/05_ticket_updated.png` |

Lệnh kiểm tra WebSocket không cần trình duyệt (tùy chọn, CloudShell có Node.js):

```bash
npx --yes wscat -c "$WS?queueId=noi-tong-quat"
# Mở CloudShell tab thứ 2: curl -X POST $API/queues/noi-tong-quat/call-next -d '{}'
# Tab 1 nhận được JSON {"type":"QUEUE_UPDATE", ...}
```
