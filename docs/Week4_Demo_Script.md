# Kịch bản Quay Video Demo (≤ 10 phút) – Patient Queue System

- **Tổng thời lượng mục tiêu:** **9 phút 20 giây** *(dư 40 giây đệm dưới mốc 10 phút)*.
- **Phân vai liền mạch (không cắt lẻ tab, chia đều thời lượng):**
  - **Phan Minh Nguyệt Anh (24110004) – `0:00 – 4:50` (~4 phút 50 giây):** Giới thiệu → Kiến trúc AWS v2 → Kiosk lấy số → Tra cứu `accessCode` → Đăng nhập nhân viên & thao tác Quản lý hàng đợi (Bỏ qua, Gọi lại phiếu `SKIPPED` ≤ 10 lượt).
  - **Nguyễn Bảo Ngân (24110034) – `4:50 – 9:20` (~4 phút 30 giây):** WebSocket (2 TV + Trang tra cứu tự đổi trạng thái) → Gmail SNS Email & giới hạn SMS → Lướt **1 mạch AWS Console** → Tổng kết.

---

## A. Checklist chuẩn bị TRƯỚC khi bấm quay

1. **AWS Learner Lab:** Bấm **Start Lab** (đèn xanh) → mở sẵn **5 tab AWS Console** (`us-east-1`, Account `040942503357`):
   - Tab A: **DynamoDB → `pqs-Tickets` → Explore table items**
   - Tab B: **Lambda → Functions** (lọc `pqs-`, thấy đủ **7 functions**)
   - Tab C: **API Gateway → `pqs-rest-api` → Authorizers** (`pqs-StaffAuthorizer`)
   - Tab D: **SNS → `pqs-notify` → Subscriptions** (Email `Confirmed` + `FilterPolicy`)
   - Tab E: **CloudWatch → `pqs-dashboard`** *(mở thêm tab Alarms thấy 4 Alarm `OK`)*
2. **Chạy web cục bộ:** `cd frontend && python -m http.server 8080`.
3. **Mở sẵn các tab trình duyệt:**
   - Tab 1: `http://localhost:8080/index.html` (Trang chủ)
   - Tab 2: `http://localhost:8080/patient/kiosk.html` (Kiosk lấy số)
   - Tab 3: `http://localhost:8080/staff/dashboard.html` (**chưa đăng nhập**)
   - Tab 4 & 5: `http://localhost:8080/display/noi-tong-quat.html` và `http://localhost:8080/display/nhi-khoa.html`
   - Tab 6: **Gmail** *(dùng Gmail đã từng Confirm subscription trên `pqs-notify`)*
4. **Mở sẵn ảnh sơ đồ:** `architecture/PatientQueue_Architecture_v2.png`.
5. **Trạng thái Nội tổng quát trước khi quay:** Có sẵn 1 số đang phục vụ và 2–3 số đang chờ để phiếu lấy trong demo rơi vào mốc sắp đến lượt nhanh.

---

## B. Kịch bản chi tiết từng phần

### PHẦN CỦA PHAN MINH NGUYỆT ANH (`0:00 – 4:50` · ~4 phút 50 giây)

#### 1. Giới thiệu đề tài & trang chủ (`0:00 – 0:35` · 35 giây)
- **Màn hình:** Slide tiêu đề → Tab 1 (`index.html`).
- **Lời thoại:**
  > “Chào thầy, em là Phan Minh Nguyệt Anh (24110004) cùng bạn Nguyễn Bảo Ngân (24110034). Hôm nay nhóm xin demo đồ án **Hệ thống lấy số thứ tự và gọi khám bệnh theo thời gian thực – Patient Queue Number System**, triển khai Serverless trên AWS Learner Lab (`us-east-1`, tài khoản `040942503357`). Trên trang chủ công khai, nhóm chỉ để 2 khu vực là **Lấy số khám** và **Màn hình gọi số**; trang nhân viên được tách riêng và có xác thực.”

#### 2. Kiến trúc AWS v2 (`0:35 – 1:25` · 50 giây)
- **Màn hình:** `architecture/PatientQueue_Architecture_v2.png`.
- **Lời thoại:**
  > “Đây là sơ đồ kiến trúc AWS v2 khớp hệ thống hiện tại. Toàn bộ backend là Serverless, dùng `LabRole`, không dùng EC2/NAT: gồm **API Gateway REST (`pqs-rest-api`)** có **Lambda Token Authorizer (`pqs-StaffAuthorizer`)**, **WebSocket (`pqs-ws-api`)**, **7 Lambda Python 3.12**, **3 bảng DynamoDB On-Demand**, **SNS (`pqs-notify`)**, **CloudWatch** (Dashboard + 4 Alarm `OK`), quản lý bằng **CloudFormation (`pqs-week2`)**. Riêng **S3 Bucket** nhóm giữ nguyên Block Public Access 4/4 do Learner Lab chặn CloudFront OAC, nên giao diện chạy cục bộ kết nối trực tiếp API AWS thật.”

#### 3. Bệnh nhân chọn phòng khám & lấy số (`1:25 – 2:15` · 50 giây)
- **Màn hình:** Tab 2 (`patient/kiosk.html`).
- **Thao tác:** Chọn **Đến khám trực tiếp** → **Nội tổng quát** → nhập Gmail đã confirm → bấm **Lấy số**.
- **Lời thoại:**
  > “Ở Kiosk người bệnh, em chọn **Nội tổng quát**, nhập Gmail nhận thông báo và bấm **Lấy số**. Hệ thống dùng DynamoDB Atomic Counter nên không bao giờ trùng số (đã test 20 request song song đạt 20/20). Phiếu hiện ra có **mã xác minh 6 ký tự (`accessCode`)**, thời gian chờ ước tính, và Email báo **đã xác nhận trước đó** vì backend tự gộp mã phiếu mới vào SNS Filter Policy.”

#### 4. Tra cứu phiếu khám & bảo vệ `accessCode` (`2:15 – 3:00` · 45 giây)
- **Màn hình:** `patient/ticket.html`.
- **Thao tác:** Nhập mã phiếu + **mã xác minh sai** → báo lỗi `403` → sửa **đúng mã** → hiện trạng thái phiếu & nhãn **Tự cập nhật**.
- **Lời thoại:**
  > “Khi tra cứu phiếu, nếu nhập sai mã xác minh 6 ký tự, API chặn **403** để tránh xem nhầm phiếu người khác. Nhập đúng mã thì hiện đầy đủ số người phía trước, thời gian chờ và tự kết nối WebSocket. Em giữ nguyên tab phiếu này để lát bạn Ngân demo cập nhật tự động.”

#### 5. Nhân viên đăng nhập, Bỏ qua & Gọi lại phiếu bỏ qua ≤ 10 lượt (`3:00 – 4:50` · 1 phút 50 giây)
- **Màn hình:** Tab 3 (`staff/dashboard.html`).
- **Thao tác:**
  1. Nhập `staff` + **sai mật khẩu** → báo `401` → nhập **đúng mật khẩu** → vào Dashboard, chọn **Nội tổng quát**.
  2. Chỉ vào bảng **Danh sách phiếu** (tải 1 request tối đa 200 phiếu, hiện đầy đủ toàn bộ phiếu).
  3. Bấm **Bỏ qua lượt** → phiếu chuyển `SKIPPED` và gọi số kế tiếp.
  4. Bấm nút **Gọi lại** ngay trên dòng phiếu vừa **Bỏ qua** → số đó quay lại **Đang phục vụ** (nhắc quy tắc trễ > 10 lượt sẽ hiện **Quá 10 lượt** và chặn `409`).
- **Lời thoại:**
  > “Ở trang nhân viên, nhập sai mật khẩu bị từ chối **401**; đăng nhập đúng sẽ nhận **Bearer token** HMAC-SHA256 để đi qua `pqs-StaffAuthorizer` trên API Gateway.
  >
  > Trong **Quản lý hàng đợi**, bảng danh sách hiển thị đầy đủ phiếu của phòng khám. Nếu bệnh nhân vắng mặt, em bấm **Bỏ qua lượt**; khi họ quay lại và **không trễ quá 10 lượt**, nhân viên bấm nút **Gọi lại** ngay trên dòng phiếu bỏ qua đó (nếu quá 10 lượt hệ thống khóa và yêu cầu lấy số mới). Tiếp theo bạn Ngân sẽ demo WebSocket, thông báo SNS và kiểm chứng trên AWS Console ạ.”

---

### PHẦN CỦA NGUYỄN BẢO NGÂN (`4:50 – 9:20` · ~4 phút 30 giây)

#### 6. WebSocket 2 màn hình TV & Trang tra cứu tự đổi trạng thái (`4:50 – 6:05` · 1 phút 15 giây)
- **Màn hình:** Đặt song song `staff/dashboard.html`, `display/noi-tong-quat.html`, `display/nhi-khoa.html` và tab `patient/ticket.html`.
- **Thao tác:**
  1. Bấm **Gọi số tiếp theo** ở **Nội tổng quát** cho đến khi phiếu của Nguyệt Anh còn **≤ 3 lượt** → chỉ rõ: TV Nội tổng quát đổi ngay (không `F5`), TV Nhi khoa giữ nguyên, còn trang **Tra cứu phiếu** tự chuyển sang **`Sắp đến lượt`**.
  2. Bấm **Gọi số tiếp theo** thêm đến đúng số phiếu đó → trang **Tra cứu phiếu** tự chuyển sang **`Đang được gọi / đang khám`** (*“Đến lượt bạn: mời vào Phòng 101”*).
- **Lời thoại:**
  > “Chào thầy, em là Nguyễn Bảo Ngân tiếp tục phần demo thời gian thực. Em đang mở song song 2 màn hình TV (**Nội tổng quát** và **Nhi khoa**) cùng trang **tra cứu phiếu**.
  >
  > Khi em bấm **Gọi số tiếp theo** bên Nội tổng quát, WebSocket `pqs-ws-api` chỉ đẩy `QUEUE_UPDATE` đúng phòng này nên TV Nội tổng quát đổi số ngay còn Nhi khoa giữ nguyên. Đồng thời trên trang tra cứu phiếu, khi còn **≤ 3 lượt** trạng thái tự chuyển sang **Sắp đến lượt**, và khi tới đúng lượt thì tự chuyển sang **Đang được gọi / đang khám – mời vào Phòng 101** mà không cần `F5`.”

#### 7. Kiểm tra thông báo Amazon SNS (`6:05 – 6:50` · 45 giây)
- **Màn hình:** Tab 6 (**Gmail**).
- **Thao tác:** Mở thư **“Sắp đến lượt: NTQ-…”** từ `PatientQueue <no-reply@sns.amazonaws.com>`.
- **Lời thoại:**
  > “Khi phiếu vừa chạm mốc ≤ 3 lượt, Amazon SNS đã gửi email thông báo riêng về Gmail nhờ **SNS Filter Policy** lọc đúng `ticketId`, chỉ gửi 1 lần và không chứa thông tin nhạy cảm. Riêng **SNS SMS** (+84), nhóm đã kiểm tra trên CloudShell và bị Learner Lab chặn quyền `PinpointSmsVoiceV2` (`AuthorizationError`), nên hệ thống giữ chế độ `SMS_MODE=test` và ghi nhận trung thực trong báo cáo.”

#### 8. Lướt 1 mạch AWS Console (`6:50 – 8:35` · 1 phút 45 giây)
- **Màn hình:** Chuyển liền mạch 5 tab AWS Console đã mở sẵn (`us-east-1`, Account `040942503357`), mỗi tab ~18–20 giây:
  1. **Tab A – DynamoDB (`pqs-Tickets`):** bấm **Refresh** → chỉ vào phiếu vừa demo (`accessCode`, `CALLED`, `notifiedAt`).
  2. **Tab B – Lambda:** chỉ vào danh sách đủ **7 functions `pqs-*`** (`Python 3.12`, `LabRole`).
  3. **Tab C – API Gateway:** chỉ vào `pqs-rest-api` → **`pqs-StaffAuthorizer`**.
  4. **Tab D – SNS (`pqs-notify`):** chỉ vào subscription Gmail **Confirmed** kèm **Filter Policy**.
  5. **Tab E – CloudWatch:** mở **`pqs-dashboard`** (biểu đồ Lambda, REST API, WebSocket, EMF `PatientQueue`) và tab **Alarms** (đủ **4 Alarm `OK`**), nhắc stack CloudFormation `pqs-week2` có đủ tag `Project=PatientQueueSystem`.
- **Lời thoại:**
  > “Cuối cùng em xin lướt nhanh AWS Console trên tài khoản `040942503357` để kiểm chứng dữ liệu chạy thật:
  > - **DynamoDB (`pqs-Tickets`):** Refresh lên thấy ngay phiếu vừa demo kèm `accessCode`, `CALLED` và `notifiedAt`.
  > - **Lambda:** đủ **7 function `pqs-*`** dùng Python 3.12 và `LabRole`.
  > - **API Gateway:** gắn **`pqs-StaffAuthorizer`** bảo vệ các route nhân viên.
  > - **SNS (`pqs-notify`):** subscription Email `Confirmed` có `FilterPolicy` theo `ticketId`.
  > - **CloudWatch:** Dashboard `pqs-dashboard` hiển thị đủ dữ liệu thực tế và EMF `PatientQueue`; cả **4 Alarm** đều đang **OK**, log retention 14 ngày, toàn bộ quản lý qua CloudFormation `pqs-week2` có tag `Project=PatientQueueSystem`.”

#### 9. Tổng kết & cảm ơn (`8:35 – 9:20` · 45 giây)
- **Màn hình:** Slide tổng kết.
- **Lời thoại:**
  > “Như vậy nhóm đã hoàn thiện Phase 1 đúng yêu cầu môn học: kiến trúc Serverless trên AWS, chống trùng số đồng thời, phân quyền Lambda Authorizer và `accessCode`, WebSocket thời gian thực cô lập phòng khám, thông báo SNS Email, giám sát CloudWatch và triển khai bằng CloudFormation. Hai giới hạn của Learner Lab (CloudFront OAC và SNS SMS) đều được ghi nhận trung thực và có hướng mở rộng rõ ràng. Nhóm em cảm ơn thầy đã theo dõi ạ!”
