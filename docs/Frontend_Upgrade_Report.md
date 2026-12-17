# Báo cáo nâng cấp giao diện và chức năng thực tế

**Đề tài:** Real-Time Patient Queue Number System for Medical Consultations
**Nhóm:** Phan Minh Nguyệt Anh – 24110004, Nguyễn Bảo Ngân – 24110034
**Ngày:** 18/12/2026
**Phạm vi:** chỉ nâng cấp frontend. Backend (Lambda, REST/WebSocket API, DynamoDB, SNS, LabRole) giữ nguyên như bản Week 2 đã triển khai. Hợp đồng API: [API_Contract.md](API_Contract.md).

## 1. Chức năng đã làm

### 1.1 Người bệnh (`patient/kiosk.html`, `patient/ticket.html`)

| Chức năng | Cách làm | Dữ liệu |
|---|---|---|
| Chọn hình thức khám | Hai lựa chọn: "Đến khám trực tiếp" hoặc "Đã có lịch hẹn" | – |
| Có lịch hẹn | Nhập mã, tra trong `data/appointments-demo.json`, chuyển thẳng tới chuyên khoa của lịch hẹn | **Dữ liệu thử nghiệm** `LH-TEST-01..03`, ghi rõ trên giao diện |
| Thẻ chuyên khoa | Tên, phòng, đang nhận số / tạm dừng, số người chờ, chờ dự kiến, thời gian khám trung bình. Phòng tạm dừng bị khóa | API thật |
| Xác nhận và lấy số | Hiện lại thông tin trước khi lấy; nút có trạng thái đang xử lý; chặn bấm 2 lần; 1 `requestId` cho mỗi lần lấy, chỉ thử lại khi lỗi mạng | API thật |
| Phiếu điện tử | Logo, số, mã phiếu, chuyên khoa, phòng, thời điểm, vị trí, số người phía trước, chờ dự kiến, số đang gọi. Nút In / Lưu PDF (CSS in riêng) | API thật |
| Tra cứu phiếu | Nhập mã hoặc mở `?id=`; trạng thái: đang chờ, sắp đến lượt (≤ 3 người), đang được gọi, hoàn thành, bỏ qua. Tự cập nhật qua WebSocket | API thật |
| Email thông báo | Ô chọn ghi rõ "bản thử nghiệm: email gửi tới hộp thư của nhóm". Không báo "đã đăng ký" cho người bệnh | SNS topic của nhóm |
| Hỗ trợ người lớn tuổi | Chữ lớn, tương phản cao (lưu lựa chọn), nút to, các bước đánh số, nút Quay lại, khung hướng dẫn | – |

### 1.2 Nhân viên y tế (`staff/dashboard.html`)

| Chức năng | Cách làm | Trạng thái |
|---|---|---|
| Sidebar | Tổng quan, Quản lý hàng đợi, Quản lý phòng khám, Thống kê lượt khám, Cài đặt ca trực (khóa, ghi "Week 3") | Có |
| KPI | Tổng phiếu, đang chờ, đang phục vụ, hoàn thành, bỏ qua, chờ thực tế trung bình (`calledAt − createdAt`, phiếu trong hôm nay) | Có |
| Bảng phiếu | Số thứ tự, thời gian lấy số, vị trí, trạng thái, thao tác; lọc theo trạng thái; tìm theo mã | Có (40 phiếu gần nhất) |
| Gọi số tiếp theo | `call-next` `complete` | Có |
| Bỏ qua lượt | `call-next` `skip`, có hộp xác nhận | Có |
| Gọi lại, Hoàn thành riêng, Tạm dừng / mở lại | Nút khóa, ghi "Chưa có API" | Week 3 |
| Thông báo | Có số mới, hết người chờ, phòng tạm dừng, mất/kết nối lại WebSocket, kết quả gọi số, lỗi | Có |
| Cảnh báo bảo mật | Khung nhắc trang chưa có xác thực; `deploy.sh` không đưa `staff/` lên S3 | Có |

### 1.3 Màn hình gọi số (`display/*.html`)

| Chức năng | Trạng thái |
|---|---|
| Số đang gọi cỡ rất lớn, phòng, thời điểm gọi | Có |
| 5 số tiếp theo, số người chờ, phút/lượt | Có |
| Âm báo 2 nốt nhỏ, phát 1 lần cho mỗi số mới; nút bật/tắt (mặc định tắt vì trình duyệt cần người bấm) | Có |
| Đồng hồ, hướng dẫn, thông báo phòng khám (đổi màu khi tạm dừng), mẹo sức khỏe đổi mỗi 20 giây | Có |
| WebSocket tự kết nối lại và hiện trạng thái; tự tải lại mỗi 30 giây | Có |

## 2. API đã dùng

`GET /queues`, `GET /queues/{id}`, `GET /queues/{id}/statistics`, `POST /queues/{id}/tickets`, `POST /queues/{id}/call-next` (`complete`, `skip`), `GET /tickets/{id}`, WebSocket `QUEUE_UPDATE`. Không thêm, không đổi endpoint nào.

## 3. API còn thiếu (đề xuất cho Week 3)

Chi tiết ở [API_Contract.md](API_Contract.md) mục 7.

| Thiếu | Ảnh hưởng hiện tại |
|---|---|
| Xác thực nhân viên (Cognito + authorizer) | Trang nhân viên chỉ chạy nội bộ, không đưa lên S3 |
| `action: "recall"`, `action: "finish"` | Nút Gọi lại, Hoàn thành riêng bị khóa |
| `PATCH /queues/{id}` đổi `isOpen` | Nút Tạm dừng / mở lại bị khóa (backend đã chặn lấy số khi `isOpen = false`) |
| `GET /queues/{id}/tickets` | Dashboard đọc từng phiếu, tối đa 40 request mỗi lần tải |
| Mã xác minh phiếu | Ai biết mã phiếu cũng xem được trạng thái (phiếu không có thông tin cá nhân) |
| Email riêng từng người bệnh (SNS filter policy / SES) | Email đang gửi tới hộp thư nhóm |
| `finishedAt`, thống kê theo ngày/ca, cài đặt ca trực | Thống kê theo ca tính trên trình duyệt; thời gian chờ ước tính dùng `avgServiceMinutes` cố định |
| WebSocket khi có người lấy số mới | Màn hình tự tải lại theo chu kỳ 15–30 giây |

**Cải thiện ước tính thời gian chờ** (chưa làm, cần backend): lưu `finishedAt` để có thời gian khám thực tế; dùng trung bình trượt của N lượt gần nhất thay cho `avgServiceMinutes`; trừ phần thời gian người đang khám đã dùng. Bản hiện tại vẫn là *số người phía trước × thời gian khám trung bình*.

## 4. Kết quả kiểm thử

20 mục, chạy với API thật ngày 18/12/2026, xem [tests/test-results.md](../tests/test-results.md) mục 5.

- **16 PASS** trên dữ liệu thật. Gọi số cập nhật TV và trang tra cứu sau 3,7 giây. WebSocket kết nối lại sau 4,5 giây.
- **1 PASS (giả lập phản hồi):** phòng khám tạm dừng, vì chưa có API đổi `isOpen` và nhóm không sửa dữ liệu trên AWS.
- **Nhóm tự bấm thử:** in phiếu (hộp thoại in, Playwright không điều khiển được).
- **Chưa kiểm thử:** email SNS (không bật ô email lần này; đã PASS ở Week 2).
- **Không kiểm thử được:** Gọi lại, Hoàn thành riêng, Tạm dừng / mở lại (chưa có API).

## 5. Chưa hoàn thành

- Các chức năng cần API ở mục 3.
- Bản `web/` trên S3 vẫn là bản 16/12. Muốn cập nhật: chạy lại `aws/deployment-scripts/deploy.sh` (không đưa `staff/` lên, và xóa bản `staff/` cũ trên S3 nếu có).
- Mã QR trên phiếu: chưa làm (cần thư viện tạo QR hoặc dịch vụ ngoài).

## 6. So sánh Week 2 và bản nâng cấp

| Tiêu chí | Week 2 (16/12) | Bản nâng cấp (18/12) |
|---|---|---|
| Kiosk | Một trang: chọn chuyên khoa, lấy số | 4 bước, có lịch hẹn thử nghiệm, xác nhận trước khi lấy, chống bấm 2 lần |
| Phiếu | Số và mã phiếu | Phiếu điện tử đầy đủ, in / lưu PDF |
| Theo dõi phiếu | Chỉ qua link sau khi lấy số | Trang tra cứu bằng mã, có trạng thái "Sắp đến lượt" |
| Nhân viên | Một trang: gọi số, bỏ qua, danh sách chờ | Sidebar 4 mục, KPI, bảng phiếu có lọc/tìm, thông báo, thống kê theo ca |
| Màn hình TV | Số đang gọi, 3 số tiếp theo | 5 số tiếp theo, giờ gọi, âm báo, thông báo phòng khám, mẹo sức khỏe |
| Truy cập | Cỡ chữ cố định | Chữ lớn, tương phản cao, responsive tới 390 px |
| Bảo mật | Trang nhân viên nằm chung bản S3 | Không đưa trang nhân viên lên S3 |
| Backend | – | Không đổi |

## 7. Phân chia theo giai đoạn

| Giai đoạn | Nội dung |
|---|---|
| **Week 2** (đã xong) | Backend serverless: DynamoDB atomic counter, 6 Lambda, REST + WebSocket API, SNS, S3 web riêng tư; giao diện 3 khu vực; nâng cấp giao diện ở báo cáo này |
| **Week 3** | Xác thực nhân viên (Cognito), recall / finish / pause API, API danh sách phiếu, mã xác minh phiếu, CloudWatch alarm, thu hẹp CORS, đưa trang nhân viên lên sau khi có xác thực |
| **Phase 2–3** | Email/SMS riêng từng người bệnh, lịch hẹn thật (thay file thử nghiệm), thống kê theo ngày/ca và ước tính thời gian chờ theo thời gian khám thực tế, cài đặt ca trực, QR trên phiếu, CloudFront + domain riêng |
