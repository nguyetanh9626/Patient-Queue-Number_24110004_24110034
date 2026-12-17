# Kết quả kiểm thử Week 2

Chỉ ghi kết quả đã thật sự chạy. Ca chưa chạy để trạng thái **CHƯA CHẠY**.

## 1. Kiểm thử logic trên máy (moto, không phải AWS)

Lệnh: `python -m unittest tests/test_lambda_local.py -v`

Chạy ngày 16/12/2026 trên máy cá nhân (Python 3.13, moto 5, boto3 1.45.1): **7/7 test OK**.

| Test | Nội dung | Kết quả |
|---|---|---|
| `test_list_queues` | `GET /queues` trả 3 phòng khám đúng thứ tự | OK |
| `test_counter_unique_and_wait_estimate` | 5 lần lấy số → 1..5, `peopleAhead` 0..4, thời gian chờ 0..40 phút; phòng Nhi có bộ đếm riêng bắt đầu từ 1 | OK |
| `test_retry_same_request_id_returns_same_ticket` | Gửi 2 lần cùng `requestId` → 201 rồi 200, cùng `ticketId`, `lastIssued` chỉ tăng 1 | OK |
| `test_invalid_input` | queueId sai/không tồn tại, body hỏng, `notify` sai kiểu, ticketId sai, action sai → 400/404 | OK |
| `test_call_next_flow` | Gọi số, bỏ qua (SKIPPED), số người phía trước giảm, hết người chờ → 409, thống kê đúng | OK |
| `test_notify_once_when_within_three_turns` | Phiếu có `notify` nhận đúng 1 thông báo khi vào nhóm 3 lượt kế tiếp | OK |
| `test_websocket_connect_disconnect` | `$connect` lưu kết nối, queueId sai bị từ chối (400), `$disconnect` xóa | OK |

Lỗi tìm được nhờ test local: lúc đầu `TransactWriteItems` luôn thất bại (`unhashable type: 'dict'`) vì code tự chuyển giá trị sang dạng `{"S": ...}` trong khi `dynamodb.meta.client` (client của resource) đã tự chuyển kiểu → bị chuyển 2 lần. Sửa: truyền giá trị Python thường.

Giới hạn: moto chạy trong bộ nhớ, **không** kiểm chứng được tính đồng thời thật của atomic counter, quyền LabRole, API Gateway, WebSocket, SNS email. Những phần này phải kiểm thử trên AWS (mục 2).

Ngoài ra đã mở thử 4 trang giao diện trên trình duyệt với API giả lập cục bộ (chạy đúng code Lambda trên moto): lấy số, gọi số, màn hình gọi số, trang phiếu hiển thị đúng; WebSocket chưa thử được vì cần API Gateway thật.

## 2. Kiểm thử trên AWS Learner Lab

Tài khoản: `040942503357` · Region: `us-east-1` · Ngày: 16/12/2026 (ảnh Lambda, S3 chụp thêm 17–18/12) · Người chạy theo phân công trong worklog: Phan Minh Nguyệt Anh – TC01, TC03, TC04, TC04b, TC05, TC05b, TC06; Nguyễn Bảo Ngân – TC02, TC07, TC08, TC08b, TC08c, TC09, TC10

| STT | Trường hợp | Kết quả thực tế | Trạng thái | Minh chứng |
|---|---|---|---|---|
| TC01 | Web lưu trên S3 (riêng tư), giao diện chạy trên máy với API thật | 17/12 11:49: S3 `pqs-web-…/web/` có 7 object (`assets/`, `config.js`, 5 trang html), upload lúc 13:54 16/12 bởi `deploy.sh`. 18/12 00:12: mở trực tiếp `https://pqs-web-040942503357-us-east-1.s3.us-east-1.amazonaws.com/web/index.html` → `AccessDenied` (bucket vẫn riêng tư như Week 1). Giao diện chạy trên máy (`python -m http.server 8080`) gọi API thật: xem TC07–TC10. Ghi chú: bản trên S3 là bản trước khi sửa lỗi CORS trong `api.js`; lần chạy `deploy.sh` sau sẽ cập nhật. Dòng chữ CSS lạ ở đầu ảnh là do tiện ích trình duyệt chèn vào, không phải nội dung S3 | **PASS** | `S3/01_s3_web_objects.png`, `S3/03_s3_direct_access_denied.png`, `S3/04_kiosk_wait_estimate.png` |
| TC02 | Phiếu lưu trong DynamoDB | 15:13: Console → Tables: `pqs-Connections` (PK `connectionId`, 1 index), `pqs-Queues` (PK `queueId`), `pqs-Tickets` (PK `queueId`, SK `ticketNumber`), cả 3 Active. 15:14: Scan `pqs-Tickets` → 37 item, gồm phiếu WAITING/CALLED/COMPLETED, `notify`, `notifiedAt`, và bản ghi chống trùng `REQ#…`. 15:14: Scan `pqs-Queues` → 3 phòng; `noi-tong-quat` có `lastIssued = 8`, `currentNumber = 8`; `tai-mui-hong` có `lastIssued = 21` (20 phiếu của TC03 + 1) | **PASS** | `DynamoDB/01_tables.png`, `02_ticket_items.png`, `03_queue_counter.png` |
| TC03 | Atomic counter – 20 request đồng thời | Lần 3 (14:11, sau khi sửa script; file `evidence/Week2/test_output_20261216_0711.txt`): 20 request `POST /queues/tai-mui-hong/tickets`, 10 song song → **20/20 HTTP 201**, số cấp: 1–20, **số bị trùng: 0**. (Lần 1, 2 lỗi do script test – mục 3) | **PASS** | `evidence/Week2/DynamoDB/04_atomic_counter_test.png` |
| TC04 | Lambda Test trên Console | 18/12 00:02: Lambda → Event Functions có đủ 6 function `pqs-…` (Python 3.12). 18/12 00:05: `pqs-CreateTicket` → Test với `backend/test-events/create-ticket.json` → “Executing function: succeeded”, `statusCode: 201`, cấp `NTQ-009` (`ticketNumber 9`, WAITING, `peopleAhead 0`), header CORS đúng; Duration 436 ms, bộ nhớ dùng 90/128 MB | **PASS** | `Lambda/01_functions_list.png`, `Lambda/02_createticket_test.png` |
| TC04b | Dữ liệu không hợp lệ | 14:03 và 14:06: queueId sai → 400, phòng không tồn tại → 404, body `{not json` → 400, ticketId `abc` → 400, action `xoa` → 400, đều có thông báo lỗi tiếng Việt | **PASS** | `evidence/Week2/API_Gateway_REST/03_test_invalid_input_callnext.png` |
| TC05 | REST lấy số | 14:11: `POST /queues/noi-tong-quat/tickets {"notify":true}` → **201**, `NTQ-005`, đang gọi NTQ-002, `peopleAhead` 2, `estimatedWaitMinutes` 20 | **PASS** | `evidence/Week2/test_output_20261216_0711.txt` |
| TC05b | Retry cùng requestId | 14:11: 2 lần `requestId=test-1797405106` → lần 1 **201** `noi-tong-quat-6` (`duplicate:false`), lần 2 **200** cùng `noi-tong-quat-6` (`duplicate:true`), không tạo phiếu mới | **PASS** | `evidence/Week2/test_output_20261216_0711.txt` |
| TC06 | REST xem hàng đợi / phiếu / thống kê | 14:11: `GET /queues` → 200 (3 phòng khám); `GET /queues/noi-tong-quat` → 200 (đang gọi NTQ-002, 4 số chờ NTQ-003…006); `GET /tickets/noi-tong-quat-1` → 200 (COMPLETED); `/statistics` → 200 (totalIssued 6, WAITING 4, CALLED 1, COMPLETED 1) | **PASS** | `evidence/Week2/test_output_20261216_0711.txt`, `evidence/Week2/API_Gateway_REST/03_test_invalid_input_callnext.png` |
| TC07 | WebSocket kết nối | 14:50: `display.html?queueId=noi-tong-quat` (Cốc Cốc, giao diện chạy trên máy) hiện “Đã kết nối thời gian thực”, số đang gọi NTQ-004, chờ NTQ-005, NTQ-006 | **PASS** | `evidence/Week2/API_Gateway_WebSocket/02_display_connected_before_call.png` |
| TC08 | WebSocket cập nhật khi gọi số | 14:51: gọi NTQ-005 → “gửi tới 1 màn hình”; màn hình gọi số hiện NTQ-005 (ảnh 06, giờ cập nhật 14:54:26 nên chưa đủ để kết luận). 15:02: chạy lại, đặt trang staff và trang phiếu NTQ-008 cạnh nhau, bấm “Gọi số tiếp theo” → “Đã gọi số NTQ-007 · gửi tới 2 màn hình” (`websocket.sent = 2`: màn hình gọi số + trang phiếu). Trang phiếu tự đổi “Đang gọi” thành NTQ-007, hiện 0 người phía trước, không tải lại | **PASS** | `API_Gateway_WebSocket/05_staff_call_sent_1_screen.png`, `06_display_after_call_NTQ-005.png`, `07_staff_call_and_ticket_live_NTQ-007.png` |
| TC08b | Chỉ gửi đúng phòng khám | 15:05: mở `display.html?queueId=nhi` (đã kết nối thời gian thực, đang hiện NHI-001) cạnh trang staff phòng Nội tổng quát. Bấm “Gọi số tiếp theo” → “Đã gọi số NTQ-008 · gửi tới 1 màn hình” (tab còn lại là trang phiếu NTQ-008). Màn hình Nhi vẫn hiện NHI-001, không nhận tin | **PASS** | `API_Gateway_WebSocket/08_queue_isolation_nhi_unchanged.png` |
| TC08c | Dọn kết nối đã đóng | 15:08: DynamoDB Console → Explore items `pqs-Connections` → Scan: `Items returned: 2` (đang mở tab màn hình Nhi + trang phiếu). Đóng các tab, 15:10 Scan lại: `Items returned: 1`, chỉ còn `queueId = noi-tong-quat` (tab “Màn hình gọi số” còn mở). Kết nối của tab đã đóng bị `$disconnect` xóa | **PASS** | `API_Gateway_WebSocket/09_connections_before_close_2_items.png`, `10_connections_after_close_1_item.png` |
| TC09 | SNS email sắp đến lượt | 14:06 publish cho NTQ-003, 14:11 cho NTQ-005 (`notified` trong kết quả CallNext). Email thử nghiệm nhận thư “Sắp đến lượt: NTQ-005” từ `no-reply@sns.amazonaws.com` lúc 14:11, nội dung: phòng khám Nội tổng quát (Phòng 101), còn khoảng 1 người phía trước; không có thông tin cá nhân | **PASS** | `evidence/Week2/SNS/03_email_received.png`, `evidence/Week2/DynamoDB/04_atomic_counter_test.png` |
| TC10 | Ước tính thời gian chờ | API (14:11, phòng Nội tổng quát 10 phút/lượt – giả lập): NTQ-005 có 2 người phía trước → 20 phút; NTQ-006 có 3 người → 30 phút; phiếu mới khi có 4 người chờ → 40 phút. Kiosk (14:57:46): NTQ-007, 1 người phía trước → “khoảng 10 phút”, có ghi chú đây là ước tính. Trang phiếu (15:02): NTQ-008, sau khi gọi NTQ-007 → 0 người phía trước, “Bạn là người kế tiếp” | **PASS** | `test_output_20261216_0711.txt`, `S3/04_kiosk_wait_estimate.png`, `API_Gateway_WebSocket/07_staff_call_and_ticket_live_NTQ-007.png` |

## 3. Lỗi gặp khi kiểm thử và cách sửa

| Ngày | Lỗi | Nguyên nhân | Cách sửa |
|---|---|---|---|
| 16/12/2026 | TC03: 20/20 request trả 400 `Body phải là JSON hợp lệ` | `xargs -I{}` thay cả `{}` trong body `-d '{}'` bằng số thứ tự (1..20) → Lambda nhận body là số, từ chối đúng thiết kế | Đổi placeholder thành `-I@` trong `tests/run-aws-tests.sh`. Sửa bằng `sed` trên CloudShell không ăn (ký tự bị đổi khi dán) → upload file script đã sửa, chép đè. Chạy lại 14:11: PASS |
| 16/12/2026 | Kiosk chạy trên máy báo `Không tải được danh sách phòng khám: Failed to fetch` | `api.js` luôn gửi `Content-Type: application/json` kể cả với GET → trình duyệt gửi preflight `OPTIONS /queues`; route GET không có OPTIONS → API Gateway trả 403 → trình duyệt chặn (CORS). Test local trước đó không phát hiện vì cùng origin | Chỉ gửi `Content-Type` khi có body (POST) → GET là simple request, không preflight. Kiểm tra lại: kiosk tải được 3 phòng khám |

## 4. Kiểm thử giao diện thiết kế lại (3 khu vực), 18/12/2026

Người chạy: Claude Code (Playwright, Chromium), dưới sự giám sát của nhóm. Giao diện chạy trên máy (`python -m http.server 8080`) và gọi **API thật** trên AWS (`414ygqbd1a`, `08zltz3wki`). Không có dữ liệu giả. Backend không bị sửa: code Lambda so khớp từng file với gói đã deploy, xem `docs/API_Contract.md`.

| # | Kiểm tra | Kết quả thực tế | Đánh giá |
|---|---|---|---|
| 1 | Trang chủ `index.html` | Hiện 3 khu vực, link đúng tới từng khu vực | PASS |
| 2 | Kiosk: danh sách chuyên khoa | 3 chuyên khoa từ `GET /queues`, kèm số người chờ thật (NTQ 1, Nhi 0, TMH 20) | PASS |
| 3 | Kiosk: lấy số | 00:28:40: cấp **NTQ-010**, mã phiếu `noi-tong-quat-10`, đang gọi NTQ-008, 1 người phía trước, khoảng 10 phút | PASS |
| 4 | Nhân viên: gọi số tiếp theo | 00:28: “NTQ-008 → hoàn thành; đã gọi NTQ-009 · gửi tới 2 màn hình”; thống kê đổi: đã hoàn thành 7 → 8 | PASS |
| 5 | Màn hình gọi số nhận WebSocket | `display/noi-tong-quat.html` đổi NTQ-008 → NTQ-009 sau **2,5 giây**, không tải lại trang (chu kỳ tự tải lại là 30 giây) | PASS |
| 6 | Nhân viên: bỏ qua (vắng mặt) | 00:29:34: “NTQ-009 → vắng mặt; đã gọi NTQ-010 · gửi tới 3 màn hình”; thống kê: Bỏ qua 1 | PASS |
| 7 | Trang phiếu tự cập nhật | `patient/ticket.html?id=noi-tong-quat-10` tự đổi “Đang chờ” → “Mời bạn vào Phòng 101 / Đang được gọi” | PASS |
| 8 | Hết người chờ | Nút đổi thành “Không còn người chờ” và bị khóa; danh sách hiện trạng thái rỗng | PASS |
| 9 | Trạng thái lỗi (chặn mạng tới API) | Kiosk và dashboard hiện “Không tải được… Failed to fetch” kèm nút Thử lại; TV hiện “Không tải được dữ liệu. Đang thử lại…” | PASS |
| 10 | CORS / sai URL | Không có lỗi console nào ngoài `favicon.ico` 404 của server tĩnh trên máy | PASS |
| 11 | Link cũ | `kiosk.html`, `staff.html`, `display.html?queueId=nhi`, `ticket.html?id=…` chuyển đúng sang trang mới | PASS |
| 12 | Responsive | Kiosk ở 820 px (máy tính bảng), TV ở 1920×1080, dashboard ở 1440 px: không vỡ bố cục. Đã sửa lỗi bảng chờ bị vỡ do trùng class `.next` | PASS |
| 13 | Gọi lại / Hoàn thành riêng | **Không kiểm thử được**: backend chưa có API, nút bị khóa và ghi rõ lý do | Chưa có API (Week 3) |

Dữ liệu sinh ra trên AWS khi kiểm thử (đều là dữ liệu giả lập): NTQ-010 mới; NTQ-008 COMPLETED; NTQ-009 SKIPPED; NTQ-010 đang được gọi. Bản `web/` trên S3 **chưa** được cập nhật giao diện mới; muốn cập nhật thì chạy lại `deploy.sh`.

## 5. Kiểm thử bản nâng cấp giao diện, 18/12/2026 (01:27 – 01:32)

Người chạy: Claude Code (Playwright, Chromium), dưới sự giám sát của nhóm. Giao diện chạy trên máy và gọi **API thật** trên AWS. Backend không đổi. Dòng có ghi "giả lập phản hồi" dùng `page.route` để sửa phản hồi **trong trình duyệt**, không sửa dữ liệu trên AWS.

| # | Kiểm tra | Kết quả thực tế | Đánh giá |
|---|---|---|---|
| 1 | Kiosk: đến khám trực tiếp | Chọn hình thức → chọn Nội tổng quát → xác nhận (0 người chờ, "Không phải chờ") → lấy số: **NTQ-011**, mã `noi-tong-quat-11`, thứ 1, đang gọi NTQ-010 | PASS |
| 2 | Kiosk: chống bấm 2 lần | Bấm "Lấy số" 2 lần liên tiếp: chỉ **1** request POST được gửi | PASS |
| 3 | Kiosk: có lịch hẹn | Mã sai `LH-SAI-99`: báo "Không tìm thấy lịch hẹn…". Mã `lh-test-02` (chữ thường): nhận đúng, chuyển thẳng tới Nhi khoa, ghi "Có lịch hẹn LH-TEST-02 (thử nghiệm)". Không bấm lấy số | PASS |
| 4 | Phiếu điện tử | Có logo, chuyên khoa, phòng, số, mã phiếu, thời điểm, vị trí, số người phía trước, thời gian chờ, số đang gọi; nút In / Lưu PDF, Theo dõi phiếu, Xong | PASS |
| 5 | Tra cứu phiếu | `?id=noi-tong-quat-11`: "Sắp đến lượt / Bạn là người kế tiếp". Mã `abc`: báo sai định dạng. `noi-tong-quat-999`: "Không tìm thấy phiếu" | PASS |
| 6 | Dashboard: tổng quan | KPI 3 phòng: đã cấp 33, chờ 21, phục vụ 3, hoàn thành 8, bỏ qua 1, chờ thực tế TB 9 phút (3 lượt hôm nay) | PASS |
| 7 | Dashboard: bảng phiếu, lọc, tìm | Bảng 11 phiếu NTQ (số, giờ lấy số, vị trí, trạng thái, link); lọc "Bỏ qua" còn 1 dòng (NTQ-009); tìm "011" còn 1 dòng | PASS |
| 8 | Gọi số tiếp theo | 01:29:21 "NTQ-010 → hoàn thành. Đã gọi NTQ-011, gửi tới 3 màn hình." TV đổi sang NTQ-011 sau **3,7 s**, trang tra cứu đổi sang "Đến lượt bạn: mời vào Phòng 101" sau 3,7 s | PASS |
| 9 | Bỏ qua lượt | Hộp xác nhận "Ghi số TMH-001 là vắng mặt…"; 01:29:58 "TMH-001 → bỏ qua (vắng mặt). Đã gọi TMH-002, gửi tới 2 màn hình." | PASS |
| 10 | Màn hình gọi số | TMH-002 cỡ lớn, "Gọi lúc 01:30:04", 5 số tiếp theo TMH-003 → TMH-007, 19 người chờ, hướng dẫn, thông báo phòng khám, mẹo sức khỏe | PASS |
| 11 | Âm báo | Bật âm báo: khi có số mới phát đúng 1 lần (2 nốt). Nút đổi "Tắt âm báo", lưu lựa chọn trong `localStorage` | PASS |
| 12 | WebSocket tự kết nối lại | Đóng cưỡng bức socket của TV: hiện "Mất kết nối, đang kết nối lại…", kết nối lại sau **4,5 s** | PASS |
| 13 | Phòng khám tạm dừng (giả lập phản hồi `isOpen=false` cho TMH) | Kiosk: thẻ TMH bị khóa, nhãn "Tạm dừng nhận số". TV: khung thông báo đổi màu cảnh báo, ghi "tạm dừng nhận số mới" | PASS (giả lập) |
| 14 | Chữ lớn + tương phản cao | Thêm class `big hc`, lưu lại khi tải trang; không tràn ngang ở 390 px | PASS |
| 15 | Lỗi mạng (chặn API) | Kiosk: "Không tải được danh sách chuyên khoa: Failed to fetch" + Thử lại; dashboard: "Không tải được dữ liệu…" + Thử lại | PASS |
| 16 | Responsive | Kiosk 390 px và 1280 px, dashboard 390 px và 1440 px, TV 1600×900: không tràn ngang | PASS |
| 17 | Thống kê, quản lý phòng khám | Bảng theo phòng (tỉ lệ hoàn thành NTQ 90%), bảng theo ca hôm nay; bảng phòng khám chỉ đọc, nút Tạm dừng bị khóa | PASS |
| 18 | In phiếu / Lưu PDF | Nút gọi hộp thoại in của trình duyệt, CSS in chỉ giữ phiếu. **Chưa kiểm thử tự động** (hộp thoại in không điều khiển được bằng Playwright); nhóm đã tự bấm thử trên trình duyệt | Đạt (nhóm tự bấm thử) |
| 19 | Email SNS khi còn 3 lượt | Không bấm ô email khi lấy số NTQ-011, nên không gửi email. Chức năng giữ nguyên như Week 2 (đã PASS ở TC SNS) | Không kiểm thử lại |
| 20 | Gọi lại, Hoàn thành riêng, Tạm dừng / mở lại | **Không kiểm thử được**: backend chưa có API, nút bị khóa và ghi rõ lý do | Chưa có API (Week 3) |

Lỗi tìm thấy và đã sửa trong lần kiểm thử này: dashboard bị lỗi khi mở thẳng mục "Quản lý hàng đợi" trước khi chọn phòng khám; thông báo "hết người chờ" bị lặp do 2 lần tải dữ liệu chạy song song; "Chờ thực tế TB" ra 35 giờ vì tính cả phiếu lấy từ hôm trước (nay chỉ tính phiếu lấy số và được gọi trong hôm nay); logo trên TV thành ô trắng; stepper đánh số 1-3-4 khi có lịch hẹn; tiêu đề tab giữ phiếu cũ khi tra cứu lỗi.

Dữ liệu sinh ra trên AWS (dữ liệu giả lập): NTQ-011 mới, NTQ-010 COMPLETED, NTQ-011 đang được gọi; TMH-001 SKIPPED, TMH-002 đang được gọi.
