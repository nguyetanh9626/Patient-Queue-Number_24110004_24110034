# API Contract – Patient Queue System (cập nhật Week 3)

Tài liệu này ghi lại **hợp đồng API** giữa frontend và backend AWS (stack `pqs-week2`, `us-east-1`). Nội dung khớp với mã nguồn hiện tại trong `backend/lambda/*.py` và `backend/template.yaml`.

> **Cập nhật Week 3 (thống nhất phương án bảo mật):**
> - Thêm endpoint đăng nhập `POST /staff/login` và **API Gateway Lambda Token Authorizer (`pqs-StaffAuthorizer`)** bảo vệ 4 route nhân viên (`POST /queues/{queueId}/call-next`, `PATCH /queues/{queueId}`, `GET /queues/{queueId}/statistics`, `GET /queues/{queueId}/tickets`) bằng header `Authorization: Bearer <token>`. Đã gỡ bỏ `API Key` để không chồng chéo 2 cơ chế bảo mật.
> - Thêm route `GET /queues/{queueId}/tickets?status=&limit=` (tải danh sách phiếu 1 request), `PATCH /queues/{queueId}` (`isOpen`), thao tác `recall` và `finish` trong `call-next`.
> - Thêm mã xác minh 6 ký tự `accessCode` khi tạo phiếu (`GET /tickets/{ticketId}?code=...`, tương thích ngược với phiếu cũ Week 2).
> - Thu hẹp CORS qua tham số `AllowedOrigin`; bổ sung `Authorization` vào `Access-Control-Allow-Headers` và `PATCH` vào `Access-Control-Allow-Methods`.
> - Bổ sung đăng ký Email riêng theo phiếu bằng **SNS Filter Policy** (`MessageAttributes.ticketId`) và tích hợp SNS SMS (`SMS_MODE=test|live`).

## 1. Địa chỉ

| Thành phần | Giá trị | Nguồn |
|---|---|---|
| REST API | `https://414ygqbd1a.execute-api.us-east-1.amazonaws.com/prod` | Output `RestApiUrl` |
| WebSocket API | `wss://08zltz3wki.execute-api.us-east-1.amazonaws.com/prod` | Output `WebSocketUrl` |
| Region | `us-east-1` | |
| SNS topic | `pqs-notify` | Output `TopicArn` |

Frontend không ghi cứng các URL này. Chúng nằm trong `frontend/config.js`, file do `deploy.sh` tạo, gitignore, không chứa bí mật:

```js
window.PQS_CONFIG = { API_URL: "<RestApiUrl>", WS_URL: "<WebSocketUrl>" };
```

## 2. Quy ước chung của REST API

- Body request và response đều là JSON UTF-8.
- Mọi response (kể cả lỗi 4xx/5xx từ API Gateway) có header CORS: `Access-Control-Allow-Origin: <AllowedOrigin>` (mặc định `*`, có thể đặt `http://localhost:8080`), `Access-Control-Allow-Headers: Content-Type,Authorization`, `Access-Control-Allow-Methods: GET,POST,PATCH,OPTIONS`.
- Lỗi luôn có dạng `{"error": "<thông báo tiếng Việt>"}` (hoặc `401 Unauthorized` / `403 Explicit Deny` do API Gateway Lambda Authorizer chặn trước khi gọi Lambda).
- Các route có `OPTIONS` (preflight): `/staff/login`, `/queues/{queueId}`, `/queues/{queueId}/tickets`, `/queues/{queueId}/call-next`, `/queues/{queueId}/statistics`.
- Throttling của stage `prod`: rate 20, burst 10 (bảo vệ giới hạn 10 Lambda đồng thời của Learner Lab).
- **Xác thực & Phân quyền (Week 3):** 4 route nhân viên yêu cầu header `Authorization: Bearer <token>` (lấy từ `POST /staff/login`, xác minh bởi `pqs-StaffAuthorizer`). Các route người bệnh (`GET /queues`, `GET /queues/{id}`, `POST /queues/{id}/tickets`, `GET /tickets/{id}?code=...`) không cần tài khoản nhân viên.
- `queueId`: `^[a-z0-9-]{2,40}$`. `ticketId` = `<queueId>-<ticketNumber>`, ví dụ `noi-tong-quat-9`.
- Giờ dạng ISO UTC `YYYY-MM-DDTHH:MM:SSZ`.

## 3. Endpoint

| # | Method + path | Lambda | Dùng ở giao diện |
|---|---|---|---|
| 1 | `GET /queues` | `pqs-GetQueue` | Kiosk, dashboard nhân viên |
| 2 | `GET /queues/{queueId}` | `pqs-GetQueue` | Kiosk (số người chờ), dashboard, màn hình gọi số |
| 3 | `GET /queues/{queueId}/statistics` *(cần `Bearer token`)* | `pqs-GetQueue` | Dashboard nhân viên |
| 4 | `POST /queues/{queueId}/tickets` | `pqs-CreateTicket` | Kiosk |
| 5 | `POST /queues/{queueId}/call-next` *(cần `Bearer token`)* | `pqs-CallNext` | Dashboard nhân viên (`complete`, `skip`, `recall`, `finish`) |
| 6 | `GET /tickets/{ticketId}?code=<accessCode>` | `pqs-GetTicket` | Trang phiếu của người bệnh |
| 7 | `GET /queues/{queueId}/tickets?status=&limit=` *(cần `Bearer token`, Week 3)* | `pqs-GetQueue` | Dashboard nhân viên (bảng phiếu) |
| 8 | `PATCH /queues/{queueId}` *(cần `Bearer token`, Week 3)* | `pqs-CallNext` | Dashboard nhân viên (tạm dừng / mở lại `isOpen`) |
| 9 | `POST /staff/login` *(công khai, Week 3)* | `pqs-StaffAuthorizer` | Form đăng nhập nhân viên |

### 3.1 `GET /queues` → 200

```json
{"queues": [{"queueId": "noi-tong-quat", "queueName": "Nội tổng quát", "room": "Phòng 101",
             "prefix": "NTQ", "isOpen": true, "avgServiceMinutes": 10}]}
```

### 3.2 `GET /queues/{queueId}` → 200 (gọi là *queue summary*)

```json
{"queueId": "noi-tong-quat", "queueName": "Nội tổng quát", "room": "Phòng 101",
 "currentNumber": 8, "currentDisplay": "NTQ-008", "lastIssued": 9,
 "waitingCount": 1, "waiting": [{"ticketNumber": 9, "displayNumber": "NTQ-009"}],
 "avgServiceMinutes": 10, "estimatedWaitMinutesForNewTicket": 10,
 "lastCalledAt": "2026-12-16T08:05:30Z"}
```
`waiting` có tối đa 50 phần tử. `currentDisplay` = `null` khi chưa gọi số nào. Lỗi: 400 (`queueId` sai), 404 (không có phòng khám).

### 3.3 `GET /queues/{queueId}/statistics` → 200

```json
{"queueId": "noi-tong-quat", "queueName": "Nội tổng quát", "totalIssued": 9, "totalTickets": 9,
 "byStatus": {"WAITING": 1, "CALLED": 1, "COMPLETED": 7, "SKIPPED": 0},
 "currentNumber": 8, "avgServiceMinutes": 10, "estimatedWaitMinutesForNewTicket": 10}
```

### 3.4 `POST /queues/{queueId}/tickets`

Request (body không bắt buộc): `{"requestId": "<8–64 ký tự [A-Za-z0-9-]>", "notify": true|false, "phoneNumber": "<SĐT Việt Nam 0xxxxxxxxx hoặc +84xxxxxxxxx>", "email": "<email nhận thông báo riêng qua SNS Filter Policy>"}`

- 201: cấp số mới. 200: `requestId` đã dùng, trả lại phiếu cũ (`duplicate: true`).
- Lỗi: 400 (dữ liệu sai, `phoneNumber` hoặc `email` không hợp lệ), 404, 409 (phòng khám tạm ngừng `isOpen=false`), 500.
- Nếu có `phoneNumber`: chuẩn hóa sang E.164 (`+84...`), lưu trong `pqs-Tickets` với `smsStatus: "PENDING"`, response trả `phoneMasked` (`+84912***678`). Khi còn ≤ 3 lượt, `pqs-CallNext` xử lý theo `SMS_MODE` (`live` gọi `sns.publish(PhoneNumber=...)` → `SENT` hoặc `FAILED`; `test` ghi `TEST_MODE_NOT_SENT` + `smsPreview`, không giả lập thành công).
- Nếu có `email` *(Week 3/4)*: đăng ký SNS Subscription với `FilterPolicy: {"ticketId": [ticketId]}` và trả `emailMasked`, `emailStatus` (`PENDING_CONFIRMATION` nếu đăng ký mới, `CONFIRMED` nếu email đã từng xác nhận trước đó và được tự động gộp thêm `ticketId` vào `FilterPolicy`, hoặc `SUBSCRIBE_FAILED` nếu lỗi SNS).

```json
{"ticketId": "noi-tong-quat-9", "queueId": "noi-tong-quat", "queueName": "Nội tổng quát",
 "ticketNumber": 9, "displayNumber": "NTQ-009", "status": "WAITING", "createdAt": "2026-12-17T17:05:59Z",
 "currentNumber": 8, "currentDisplay": "NTQ-008", "peopleAhead": 0, "estimatedWaitMinutes": 0,
 "avgServiceMinutes": 10, "duplicate": false, "note": "Thời gian chờ chỉ là ước tính, …"}
```

### 3.5 `POST /queues/{queueId}/call-next`

Request: `{"action": "complete" | "skip" | "recall" | "finish" | "recall-skipped", "ticketNumber": <int, bắt buộc khi action="recall-skipped">}` (mặc định `complete`)

| action | Phiếu đang gọi (nếu đang `CALLED`) | Phiếu kế tiếp / mục tiêu |
|---|---|---|
| `complete` | → `COMPLETED` | `WAITING` → `CALLED` |
| `skip` | → `SKIPPED` (vắng mặt) | `WAITING` → `CALLED` |
| `recall` *(Week 3)* | Giữ `CALLED`, cập nhật `lastCalledAt`, phát WebSocket `recall: true` | Không đổi |
| `finish` *(Week 3)* | → `COMPLETED`, lưu `finishedAt`, phát WebSocket | Không gọi số mới |
| `recall-skipped` *(Week 4)* | → `COMPLETED` (nếu đang `CALLED`) | Phiếu `ticketNumber` đang `SKIPPED` và trễ ≤ 10 lượt (`maxCalledNumber - ticketNumber ≤ 10`) → `CALLED`; quá 10 lượt trả `409` |

- 200:
```json
{"called": {"ticketId": "noi-tong-quat-9", "ticketNumber": 9, "displayNumber": "NTQ-009"},
 "previous": {"ticketNumber": 8, "status": "COMPLETED"},
 "queue": { …queue summary như 3.2… },
 "websocket": {"sent": 2, "removed": 0},
 "notified": ["NTQ-011"]}
```
- Lỗi: 400 (`action` sai), 404, 409 (không còn người chờ, hoặc 2 nhân viên bấm cùng lúc), 500.
- Tác dụng phụ: gửi WebSocket (mục 4) tới mọi kết nối của phòng khám; publish SNS cho phiếu `notify=true` còn ≤ 3 lượt (mỗi phiếu 1 lần).

### 3.6 `GET /tickets/{ticketId}` → 200

```json
{"ticketId": "noi-tong-quat-9", "queueId": "noi-tong-quat", "queueName": "Nội tổng quát", "room": "Phòng 101",
 "ticketNumber": 9, "displayNumber": "NTQ-009", "status": "WAITING", "createdAt": "…", "calledAt": null,
 "currentNumber": 8, "currentDisplay": "NTQ-008", "peopleAhead": 0, "estimatedWaitMinutes": 0, "note": "…"}
```
`status`: `WAITING` | `CALLED` | `COMPLETED` | `SKIPPED`. Lỗi: 400, 404.

## 4. WebSocket

- Kết nối: `wss://…/prod?queueId=<queueId>`. Nếu `queueId` sai hoặc không tồn tại → bị từ chối (400).
- Route: `$connect` (`pqs-WebSocketConnect`), `$disconnect` (`pqs-WebSocketDisconnect`). Route selection `$request.body.action`, chưa có route tùy chỉnh nào. **Client chỉ nhận, không gửi.**
- Server → client chỉ có **1 loại message**, gửi khi `call-next` thành công:
```json
{"type": "QUEUE_UPDATE", "called": {"ticketId": "…", "ticketNumber": 9, "displayNumber": "NTQ-009"},
 "…": "toàn bộ trường của queue summary (3.2) nằm ngang hàng"}
```
- API Gateway đóng kết nối sau 10 phút không hoạt động hoặc tối đa 2 giờ. Client tự nối lại sau 3 giây và tải lại dữ liệu bằng REST.
- Lấy số mới (`POST /tickets`) **không** phát WebSocket. Vì vậy màn hình và dashboard còn tự tải lại bằng REST theo chu kỳ để thấy số mới vào hàng.

## 5. DynamoDB (On-Demand)

| Bảng | Partition key | Sort key | Thuộc tính | Khác |
|---|---|---|---|---|
| `pqs-Queues` | `queueId` (S) | – | `name`, `room`, `prefix`, `avgServiceMinutes`, `isOpen`, `sortOrder`, `lastIssued` (atomic counter), `currentNumber`, `maxCalledNumber` *(Week 4)*, `lastCalledAt` | |
| `pqs-Tickets` | `queueId` (S) | `ticketNumber` (N) | `ticketId`, `displayNumber`, `status`, `notify`, `createdAt`, `calledAt`, `finishedAt`, `notifiedAt` | Bản ghi chống trùng: `queueId = REQ#<requestId>`, `ticketNumber = 0`, `ticketQueueId`, `ticketNumberRef`, `expiresAt` (TTL 24 giờ) |
| `pqs-Connections` | `connectionId` (S) | – | `queueId`, `connectedAt`, `expiresAt` (TTL 3 giờ) | GSI `queueId-index` (KEYS_ONLY) |

## 6. Giao diện đang dùng hợp đồng này

| Khu vực | Trang | Endpoint / WebSocket |
|---|---|---|
| Người bệnh | `patient/kiosk.html` | 1, 2, 4 (+ file tĩnh `data/appointments-demo.json`, dữ liệu thử nghiệm) |
| Người bệnh | `patient/ticket.html` (tra cứu phiếu) | 6 + WebSocket |
| Nhân viên y tế | `staff/dashboard.html` | 1, 2, 3, 5, 6 + WebSocket |
| Màn hình gọi số | `display/noi-tong-quat.html`, `nhi-khoa.html`, `tai-mui-hong.html` | 1 (đọc `isOpen`), 2 + WebSocket |

Dashboard dùng endpoint 6 để dựng bảng phiếu: đọc lần lượt `GET /tickets/{queueId}-{n}` cho 40 số gần nhất, tối đa 4 request song song. Đây là cách tạm vì chưa có API danh sách phiếu (xem mục 7).

Các file cũ `kiosk.html`, `staff.html`, `display.html`, `ticket.html` ở gốc `frontend/` chỉ còn chuyển hướng sang trang mới, để các link trong tài liệu và ảnh minh chứng Week 2 vẫn mở được.

## 7. Việc còn lại cho Week 3

| Việc | Lý do | Ảnh hưởng tới hợp đồng |
|---|---|---|
| Xác thực nhân viên (ví dụ Cognito + authorizer trên API Gateway) cho `POST /call-next` và `GET /statistics` | Hiện ai biết URL cũng gọi được số. Week 2 **không** làm trang đăng nhập giả | Thêm header `Authorization`. Phải thêm `Authorization` vào `Access-Control-Allow-Headers` |
| Thao tác **Gọi lại** số đang gọi | Backend chưa có; nút trên dashboard đang khóa và ghi rõ lý do | Đề xuất thêm `action: "recall"` (không đổi dữ liệu) và message WebSocket mới. Cần cập nhật tài liệu này |
| Thao tác **Hoàn thành** mà không gọi số mới | Hiện chỉ hoàn thành được cùng lúc với gọi số tiếp theo (`complete`) | Đề xuất `action: "finish"` |
| Phát WebSocket khi có người lấy số mới | Màn hình đang tự tải lại theo chu kỳ (30 giây, dashboard 15 giây) | Thêm message type mới, giữ nguyên `QUEUE_UPDATE` |
| CloudWatch: alarm lỗi 5xx, Lambda errors/throttles; log có cấu trúc | Giám sát | Không đổi |
| Thu hẹp CORS từ `*` về domain giao diện | Bảo mật | Không đổi path |
| Cập nhật bản `web/` trên S3 (`deploy.sh`) | Bản trên S3 là bản 16/12, chưa có giao diện mới | Không đổi |
| IaC: tiếp tục dùng `backend/template.yaml` | Đã có từ Week 2 | Không đổi |
| **Tạm dừng / mở lại nhận số** | Thuộc tính `isOpen` đã có và `POST /tickets` đã trả 409 khi `isOpen = false`, nhưng chưa có API để đổi | Đề xuất `PATCH /queues/{id}` body `{ "isOpen": false }`, cần xác thực nhân viên. Phát `QUEUE_UPDATE` kèm `isOpen` |
| **Danh sách phiếu của một phòng khám** | Dashboard đang đọc từng phiếu (tối đa 40 request) | Đề xuất `GET /queues/{id}/tickets?status=&limit=` (Query theo PK `queueId`), cần xác thực |
| **Mã xác minh khi tra cứu phiếu** | `ticketId` đoán được (`noi-tong-quat-12`), ai cũng xem được trạng thái phiếu người khác (phiếu không có thông tin cá nhân) | Đề xuất trả thêm `accessCode` ngẫu nhiên khi lấy số; `GET /tickets/{id}?code=` mới trả dữ liệu |
| **Email riêng cho từng người bệnh** | Hiện email thử nghiệm gửi tới topic chung của nhóm, không phải của người bệnh | Đề xuất SNS subscription có filter policy theo `ticketId`, hoặc SES; người bệnh phải xác nhận email trước. Kiosk chỉ báo "đã đăng ký" khi SNS trả trạng thái confirmed |
| **Thời gian khám thực tế và thống kê theo ca** | Chưa lưu thời điểm hoàn thành (`finishedAt`); thống kê theo ca đang tính trên trình duyệt từ 40 phiếu gần nhất | Đề xuất lưu `finishedAt`; `GET /queues/{id}/statistics?date=&shift=`; dùng thời gian khám thực tế để ước tính thời gian chờ thay cho `avgServiceMinutes` cố định |
| **Cài đặt ca trực** | Chưa có bảng/API | Đề xuất bảng `pqs-Shifts` và API CRUD có xác thực |
