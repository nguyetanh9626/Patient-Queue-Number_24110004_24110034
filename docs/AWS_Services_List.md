# Danh sách dịch vụ AWS và lý do lựa chọn

Hệ thống được thiết kế theo hướng **serverless**: không có máy chủ nào chạy liên tục, chỉ tốn tiền khi có người dùng. Cách này hợp với Learner Lab vì ngân sách có hạn và lượng người dùng của một phòng khám không lớn.

## Tóm tắt

| # | Dịch vụ | Vai trò trong hệ thống | Tuần bắt đầu dùng |
|---|---|---|---|
| 1 | Amazon API Gateway – REST API | Nhận yêu cầu lấy số, xem trạng thái, gọi số | Week 2 |
| 2 | Amazon API Gateway – WebSocket API | Đẩy số đang gọi tới màn hình phòng chờ | Week 2 |
| 3 | AWS Lambda | Chạy logic xử lý (cấp số, gọi số, tính thời gian chờ) | Week 2 |
| 4 | Amazon DynamoDB | Lưu hàng đợi, phiếu số, kết nối WebSocket | Week 2 |
| 5 | Amazon SNS | Gửi thông báo “sắp đến lượt” | Week 2 |
| 6 | Amazon S3 | Lưu trang web tĩnh (kiosk, nhân viên, màn hình) | **Week 1** (đã tạo bucket) |
| – | IAM (LabRole) | Quyền chạy cho Lambda – dùng role có sẵn | Week 1 (kiểm tra) |
| – | Amazon VPC | Kiểm tra VPC mặc định; kiến trúc serverless không bắt buộc VPC riêng | Week 1 (kiểm tra) |

---

## 1. Amazon API Gateway – REST API

**Là gì:** dịch vụ tạo “cửa ngõ” HTTP cho backend. Client gửi request tới một URL, API Gateway chuyển request đó tới Lambda và trả kết quả về.

**Dùng để làm gì trong đề tài:**

| Method | Đường dẫn | Chức năng |
|---|---|---|
| POST | `/tickets` | Bệnh nhân lấy số mới |
| GET | `/queues/{queueId}` | Xem số đang gọi, số người chờ, thời gian chờ ước tính |
| POST | `/queues/{queueId}/call-next` | Nhân viên gọi số tiếp theo |

**Vì sao chọn:**
- Lấy số và gọi số là thao tác kiểu “gửi yêu cầu – nhận kết quả”, rất hợp với REST.
- Không phải tự dựng web server, không phải lo mở port hay cân bằng tải.
- Có sẵn CORS, giới hạn số request (throttling) và tích hợp trực tiếp với Lambda.

## 2. Amazon API Gateway – WebSocket API

**Là gì:** kết nối hai chiều luôn mở giữa trình duyệt và AWS. Server có thể chủ động gửi dữ liệu xuống client mà không cần client hỏi.

**Dùng để làm gì:** màn hình phòng chờ mở một kết nối `wss://...`. Khi nhân viên gọi số mới, Lambda `CallNext` gửi số đó xuống tất cả màn hình đang kết nối (lệnh `postToConnection`).

**Vì sao chọn:**
- Yêu cầu đề tài là **thời gian thực**. Nếu dùng REST thì màn hình phải hỏi lại liên tục vài giây một lần (polling), vừa trễ vừa tốn request.
- WebSocket API có route `$connect` và `$disconnect` để biết màn hình nào đang mở, ta lưu `connectionId` vào DynamoDB.

## 3. AWS Lambda

**Là gì:** chạy một đoạn code (hàm) khi có sự kiện, không cần quản lý máy chủ. Tính tiền theo số lần chạy và thời gian chạy.

**Các hàm dự kiến (Python):**

| Hàm | Được gọi bởi | Việc làm |
|---|---|---|
| `TakeNumber` | REST `POST /tickets` | Tăng bộ đếm của hàng đợi, tạo phiếu mới |
| `GetQueueStatus` | REST `GET /queues/{id}` | Tính vị trí và thời gian chờ ước tính |
| `CallNext` | REST `POST /call-next` | Chuyển phiếu tiếp theo sang “đang gọi”, đẩy WebSocket, gửi SNS |
| `WsConnection` | WebSocket `$connect`/`$disconnect` | Lưu hoặc xóa `connectionId` |

**Vì sao chọn:**
- Mỗi thao tác chỉ chạy vài trăm mili-giây, không cần máy chạy 24/7.
- Learner Lab cho phép Lambda dùng **LabRole** làm execution role, không cần tạo role mới.
- Giới hạn 10 lần chạy đồng thời của Learner Lab vẫn đủ cho demo một phòng khám.

## 4. Amazon DynamoDB

**Là gì:** cơ sở dữ liệu NoSQL dạng key-value, không cần quản lý server, đọc/ghi rất nhanh.

**Các bảng dự kiến:**

| Bảng | Khóa | Thuộc tính chính |
|---|---|---|
| `Queues` | `queueId` (PK) | `lastIssued` (số đã cấp gần nhất), `currentServing` (số đang gọi), `avgServiceSeconds` |
| `Tickets` | `queueId` (PK) + `ticketNumber` (SK) | `status` (WAITING / CALLED / DONE / SKIPPED), `createdAt`, `calledAt`, `contact` |
| `Connections` | `connectionId` (PK) | `queueId`, `connectedAt`, `ttl` |

**Vì sao chọn:**
- Lệnh `UpdateItem` với `ADD lastIssued :1` tăng bộ đếm một cách **nguyên tử (atomic)**: hai bệnh nhân bấm cùng lúc vẫn nhận hai số khác nhau.
- Truy vấn chủ yếu theo khóa (lấy phiếu theo hàng đợi, lấy hàng đợi theo id) – đúng điểm mạnh của DynamoDB.
- Chế độ **On-Demand** chỉ trả tiền theo lượt đọc/ghi, không cần ước lượng dung lượng trước.
- So với RDS: RDS phải chạy một instance liên tục, tốn ngân sách và phải tắt sau mỗi buổi lab.

## 5. Amazon SNS (Simple Notification Service)

**Là gì:** dịch vụ gửi thông báo theo mô hình publish/subscribe, hỗ trợ SMS, email, HTTP, Lambda…

**Dùng để làm gì:** khi gọi số mới, `CallNext` kiểm tra phiếu nào còn ≤ 3 lượt và publish thông báo “Sắp đến lượt bạn” tới bệnh nhân đó.

**Vì sao chọn:**
- Có sẵn kênh SMS và email, không phải tự tích hợp nhà mạng hay mail server.
- Tách việc gửi thông báo ra khỏi logic gọi số.

**Điểm cần kiểm tra ở Week 2:** trong Learner Lab, SMS có thể bị giới hạn (SMS sandbox, chỉ gửi tới số đã xác minh). Nếu không gửi được SMS, nhóm sẽ dùng **email subscription** để demo và ghi rõ trong báo cáo.

## 6. Amazon S3

**Là gì:** dịch vụ lưu trữ đối tượng (file), bền và rẻ.

**Dùng để làm gì:** lưu các trang web tĩnh (HTML/CSS/JS): trang kiosk lấy số, trang nhân viên gọi số, trang màn hình phòng chờ. Sau này có thể lưu thêm file xuất báo cáo.

**Vì sao chọn:**
- Web phía client chỉ là file tĩnh, gọi API qua JavaScript → không cần web server.
- Chi phí gần như bằng 0 với vài file nhỏ.
- Week 1 đã tạo bucket với **Block Public Access** bật và **mã hóa SSE-S3**. Cách công khai trang web (bucket website hoặc cách khác) sẽ quyết định ở Week 2.

## 7. Dịch vụ hỗ trợ (không nằm trong danh sách bắt buộc)

| Dịch vụ | Cách dùng |
|---|---|
| IAM – **LabRole** | Execution role cho tất cả Lambda. Learner Lab không cho tạo IAM user/role, nên dùng role có sẵn. |
| Amazon VPC | Lambda, API Gateway, DynamoDB, SNS, S3 đều là dịch vụ được AWS quản lý, không cần đặt trong VPC riêng. Week 1 chỉ kiểm tra VPC mặc định để biết môi trường. Không tạo NAT Gateway (tính tiền theo giờ). |
| Amazon CloudWatch | Lambda tự ghi log vào CloudWatch Logs. Metric, alarm, dashboard sẽ làm ở Week 3. |

## 8. Phương án đã cân nhắc nhưng không chọn

| Phương án | Lý do không chọn |
|---|---|
| EC2 chạy Node.js/Socket.IO | Phải chạy máy liên tục, tự vá lỗi, phải tắt sau mỗi buổi lab → màn hình mất kết nối. |
| RDS MySQL | Tốn tiền theo giờ, không cần quan hệ phức tạp giữa các bảng. |
| Polling REST thay cho WebSocket | Trễ vài giây và tạo nhiều request thừa, không đúng yêu cầu “thời gian thực”. |
