# Thiết kế DynamoDB – Week 2

Phụ trách chính: Nguyễn Bảo Ngân. Cả 3 bảng dùng chế độ **On-Demand** (`PAY_PER_REQUEST`), mã hóa mặc định của DynamoDB, tag `Project=PatientQueueSystem`, `Owner=NguyenBaoNgan`. Bảng được tạo bằng [backend/template.yaml](../backend/template.yaml).

So với thiết kế Week 1, tên bảng thêm tiền tố `pqs-` (theo Tagging Plan), bỏ thuộc tính `contact` (không lưu số điện thoại/email của bệnh nhân), đổi trạng thái `DONE` thành `COMPLETED`.

## 1. Bảng `pqs-Queues` – phòng khám và bộ đếm

| Khóa | Kiểu | Ý nghĩa |
|---|---|---|
| `queueId` (Partition Key) | String | Mã phòng khám, ví dụ `noi-tong-quat` |

| Thuộc tính | Kiểu | Ý nghĩa |
|---|---|---|
| `name`, `room`, `prefix` | String | Tên phòng khám, số phòng, tiền tố số hiển thị (`NTQ` → `NTQ-007`) |
| `lastIssued` | Number | **Bộ đếm**: số lớn nhất đã cấp. Tăng bằng `ADD lastIssued :1` |
| `currentNumber` | Number | Số đang được gọi (0 = chưa gọi ai) |
| `avgServiceMinutes` | Number | Thời gian khám trung bình một lượt – **dữ liệu giả lập** (10/8/12 phút) |
| `isOpen`, `sortOrder` | Bool, Number | Phòng khám có nhận số không; thứ tự hiển thị trên kiosk |
| `lastCalledAt` | String (ISO, UTC) | Lần gọi số gần nhất |

Mỗi phòng khám là một item riêng → mỗi phòng khám có **bộ đếm riêng, hàng đợi riêng**.

## 2. Bảng `pqs-Tickets` – phiếu khám

| Khóa | Kiểu | Ý nghĩa |
|---|---|---|
| `queueId` (Partition Key) | String | Phiếu thuộc phòng khám nào |
| `ticketNumber` (Sort Key) | Number | Số thứ tự trong phòng khám |

| Thuộc tính | Ý nghĩa |
|---|---|
| `ticketId` | `<queueId>-<ticketNumber>`, ví dụ `noi-tong-quat-12`. Tách ngược ra được khóa nên `GET /tickets/{ticketId}` dùng `GetItem`, **không cần GSI** |
| `displayNumber` | `NTQ-012` |
| `status` | `WAITING` → `CALLED` → `COMPLETED` hoặc `SKIPPED` |
| `notify` | Người bệnh có đăng ký nhận thông báo SNS không (true/false) |
| `createdAt`, `calledAt`, `finishedAt`, `notifiedAt` | Thời điểm lấy số, được gọi, kết thúc, đã gửi SNS (ISO, UTC) |

Không lưu tên, số điện thoại, email hay thông tin sức khỏe.

**Bản ghi chống trùng khi retry** (cùng bảng, partition riêng): `queueId = "REQ#<requestId>"`, `ticketNumber = 0`, `ticketQueueId`, `ticketNumberRef`, `expiresAt`. TTL của bảng đặt trên `expiresAt` → DynamoDB tự xóa sau 24 giờ. Vì partition key bắt đầu bằng `REQ#`, Query theo một `queueId` thật không bao giờ đọc phải các bản ghi này.

Trạng thái `SERVING` (trong gợi ý đề bài) **không dùng**: `CALLED` đã có nghĩa “đang được gọi/đang phục vụ”. Thêm trạng thái riêng chỉ cần khi có nút “bắt đầu khám” – chưa có trong phạm vi Week 2.

## 3. Bảng `pqs-Connections` – màn hình đang kết nối WebSocket

| Khóa / thuộc tính | Ý nghĩa |
|---|---|
| `connectionId` (Partition Key) | Do API Gateway cấp khi màn hình kết nối |
| `queueId` | Màn hình đang hiển thị phòng khám nào |
| `connectedAt` | Thời điểm kết nối |
| `expiresAt` (TTL) | +3 giờ. API Gateway đóng kết nối sau tối đa 2 giờ; TTL dọn bản ghi nếu `$disconnect` không chạy |

**GSI `queueId-index`** (Partition Key `queueId`, projection `KEYS_ONLY`): `CallNext` Query GSI này để chỉ gửi tới màn hình **của đúng phòng khám** thay vì Scan cả bảng.

## 4. Các truy vấn

| Nghiệp vụ | Thao tác DynamoDB |
|---|---|
| Danh sách phòng khám | `Scan pqs-Queues` (chỉ vài item) |
| Cấp số mới | `UpdateItem pqs-Queues ADD lastIssued :1` (ReturnValues `UPDATED_NEW`) rồi `TransactWriteItems` ghi phiếu + bản ghi chống trùng |
| Danh sách đang chờ | `Query pqs-Tickets` `queueId = :q AND ticketNumber > :currentNumber`, lọc `status = WAITING` |
| Số người phía trước phiếu N | Như trên với `ticketNumber BETWEEN current+1 AND N-1`, `Select=COUNT` |
| Xem một phiếu | `GetItem pqs-Tickets (queueId, ticketNumber)` |
| Gọi số tiếp theo | `TransactWriteItems`: Queues `SET currentNumber` (điều kiện `currentNumber = giá trị cũ`), phiếu mới `CALLED` (điều kiện đang `WAITING`), phiếu trước `COMPLETED`/`SKIPPED` |
| Thống kê | `Query pqs-Tickets queueId = :q`, đếm theo `status` |
| Màn hình của một phòng khám | `Query pqs-Connections` index `queueId-index` |

## 5. Atomic Counter – vì sao không cấp trùng số

`UpdateItem` với `ADD lastIssued :1` được DynamoDB thực hiện **tuần tự trên cùng một item**: đọc giá trị cũ, cộng 1, ghi lại là một thao tác duy nhất phía server. Hai Lambda gửi cùng lúc thì một cái nhận 6, cái kia nhận 7 – không có khoảng hở “đọc xong chưa kịp ghi” như khi tự làm `GetItem` rồi `PutItem`. `ReturnValues=UPDATED_NEW` trả về chính số mà request đó vừa tạo ra.

Sau khi có số, phiếu được ghi với điều kiện `attribute_not_exists(ticketNumber)` – thêm một lớp bảo vệ: nếu vì lỗi nào đó số đã có phiếu thì không ghi đè.

**Khi lưu phiếu thất bại** (sau khi bộ đếm đã tăng): Lambda trả `500 "Lưu phiếu thất bại, vui lòng thử lại"` và ghi log. Số vừa tăng trở thành **số trống (gap)** – không có phiếu. Đây là đánh đổi có chủ ý: không “trả lại” số để tránh cấp trùng. `CallNext` tìm phiếu bằng Query nên tự bỏ qua số trống.

## 6. Retry – tránh tạo nhiều phiếu ngoài ý muốn

Tình huống: người bệnh bấm “Lấy số”, mạng chập chờn, trình duyệt không nhận được phản hồi và gửi lại → nếu không xử lý, một người có 2 phiếu.

Cách làm:
1. Mỗi lần bấm nút, trình duyệt tạo một `requestId` (UUID). Khi gửi lại do lỗi mạng, **dùng lại đúng `requestId` đó** ([frontend/kiosk.html](../frontend/kiosk.html)).
2. Lambda kiểm tra `REQ#<requestId>`: đã có → trả lại phiếu cũ (`200`, `duplicate: true`), **không tăng bộ đếm**.
3. Chưa có → tăng bộ đếm, rồi ghi phiếu và `REQ#<requestId>` trong **một transaction** (`TransactWriteItems`), điều kiện `attribute_not_exists`. Hai bản ghi hoặc cùng được ghi, hoặc cùng không.
4. Hai request cùng `requestId` đến gần như đồng thời: cả hai qua bước 2, nhưng chỉ một transaction thành công. Request thua nhận lỗi điều kiện, đọc lại `REQ#…` và trả về phiếu của request thắng. Số của request thua thành số trống.

Bấm nút lần mới (người khác lấy số) → `requestId` mới → phiếu mới, đúng mong muốn.

## 7. Dữ liệu mẫu

[sample-data.json](sample-data.json) (định dạng `batch-write-item`): 3 phòng khám giả lập – Nội tổng quát (`NTQ`, 10 phút/lượt), Nhi khoa (`NHI`, 8 phút), Tai Mũi Họng (`TMH`, 12 phút). `deploy.sh` chỉ nạp khi bảng `pqs-Queues` rỗng để không đặt lại bộ đếm.
