# Báo cáo Week 2 – Xây dựng các chức năng chính trên AWS

| | |
|---|---|
| Đề tài | Real-Time Patient Queue Number System for Medical Consultations |
| Môn học | Cloud Computing đợt 2 – HK1 2026-2027 |
| GVHD | Huỳnh Xuân Phụng |
| Nhóm | Phan Minh Nguyệt Anh – 24110004; Nguyễn Bảo Ngân – 24110034 |
| Thời gian Week 2 | từ 12/12/2026 đến 18/12/2026 |
| Môi trường | AWS Academy Learner Lab, tài khoản `040942503357`, Region `us-east-1` |

## 1. Giới thiệu công việc Week 2

Ở Week 1 nhóm mới có sơ đồ kiến trúc v1, tagging plan và một bucket S3 rỗng. Theo kế hoạch của môn học, Week 2 là tuần dựng các chức năng chính lên AWS và chụp minh chứng có Account ID, Region, thời gian.

Với đề tài lấy số khám bệnh, nhóm xác định "chức năng chính" gồm: người bệnh lấy được số không bị trùng, nhân viên gọi được số tiếp theo, màn hình phòng chờ nhận số mới mà không cần tải lại trang, và có email báo khi người bệnh sắp đến lượt. Tuần này nhóm làm phần backend trên AWS, giao diện web cho 3 nhóm người dùng, sau đó kiểm thử từng dịch vụ trên tài khoản Learner Lab.

## 2. Những phần đã thực hiện

### 2.1 Phần AWS

Toàn bộ tài nguyên Week 2 được viết trong một template CloudFormation (`backend/template.yaml`) và dựng bằng script `aws/deployment-scripts/deploy.sh` chạy trong CloudShell. Lúc đầu nhóm định tạo từng dịch vụ trên Console, nhưng REST API có 6 route, mỗi route lại cần cấu hình CORS và quyền gọi Lambda, nên làm tay rất dễ sót bước. Dùng template thì khi Learner Lab bị reset, nhóm chỉ cần chạy lại script là có hệ thống như cũ. Stack tên `pqs-week2`, tạo xong lúc 13:54 ngày 16/12/2026.

**Amazon S3.** Nhóm dùng lại bucket `pqs-web-040942503357-us-east-1` tạo từ Week 1. Bucket này đang bật Block Public Access cả 4 mục, nên nhóm không dùng tính năng static website hosting (muốn dùng phải mở công khai bucket). Kế hoạch ban đầu là đặt CloudFront phía trước, chỉ cho CloudFront đọc thư mục `web/`. Khi deploy, Learner Lab báo không có quyền tạo OAC, thử OAI cũng bị chặn (chi tiết ở mục 4). Cuối cùng nhóm giữ bucket riêng tư: file web vẫn được upload vào `web/`, file zip code Lambda nằm ở `deploy/`, còn giao diện thì chạy trên máy bằng `python -m http.server 8080` và gọi API thật trên AWS. Khi mở thẳng link S3 của `web/index.html` thì nhận `AccessDenied`, đúng như mong muốn.

**Amazon DynamoDB.** Có 3 bảng, đều ở chế độ On-Demand:

| Bảng | Khóa | Dùng để |
|---|---|---|
| `pqs-Queues` | PK `queueId` | Thông tin từng phòng khám: tên, phòng, `lastIssued` (số đã cấp gần nhất), `currentNumber` (số đang gọi), `avgServiceMinutes`, `isOpen` |
| `pqs-Tickets` | PK `queueId`, SK `ticketNumber` | Từng phiếu: trạng thái `WAITING`, `CALLED`, `COMPLETED`, `SKIPPED`, thời điểm lấy số, thời điểm được gọi, cờ `notify` |
| `pqs-Connections` | PK `connectionId`, GSI `queueId-index` | Các màn hình đang mở WebSocket, để biết gửi số mới cho ai |

Mỗi phòng khám có bộ đếm riêng. Khi lấy số, Lambda dùng lệnh `UpdateItem` với `ADD lastIssued :1` và đọc lại giá trị mới. DynamoDB thực hiện phép cộng này trên một item nên hai người bấm cùng lúc vẫn nhận hai số khác nhau. Nhóm không dùng cách "đọc số hiện tại rồi ghi số + 1", vì nếu hai request cùng đọc một giá trị thì sẽ cấp trùng số. Ngoài ra mỗi lần lấy số có một `requestId`; nếu trình duyệt gửi lại cùng `requestId` (ví dụ do mạng chập chờn) thì API trả lại đúng phiếu cũ chứ không tạo phiếu mới. Dữ liệu 3 phòng khám (Nội tổng quát, Nhi khoa, Tai Mũi Họng) là dữ liệu giả lập trong `database/sample-data.json`.

**AWS Lambda.** Có 6 function viết bằng Python 3.12, tất cả dùng `LabRole` làm execution role vì Learner Lab không cho tạo role mới:

| Function | Việc xử lý |
|---|---|
| `pqs-CreateTicket` | Cấp số mới, tính số người phía trước và thời gian chờ |
| `pqs-GetQueue` | Danh sách phòng khám, tình trạng một hàng đợi, thống kê theo trạng thái |
| `pqs-GetTicket` | Xem trạng thái một phiếu |
| `pqs-CallNext` | Ghi số đang gọi là hoàn thành hoặc vắng mặt, gọi số kế tiếp, gửi WebSocket, gửi SNS |
| `pqs-WebSocketConnect` | Lưu kết nối của màn hình vào `pqs-Connections` |
| `pqs-WebSocketDisconnect` | Xóa kết nối khi màn hình đóng |

Ở `pqs-CallNext`, nhóm dùng transaction có điều kiện "số đang gọi vẫn là số cũ". Nếu hai nhân viên bấm "Gọi số tiếp theo" cùng lúc thì chỉ một người thành công, người còn lại nhận lỗi 409 và giao diện tải lại dữ liệu.

**API Gateway REST API** (`pqs-rest-api`, id `414ygqbd1a`, stage `prod`) có 6 route:

| Method | Đường dẫn | Lambda |
|---|---|---|
| GET | `/queues` | `pqs-GetQueue` |
| GET | `/queues/{queueId}` | `pqs-GetQueue` |
| GET | `/queues/{queueId}/statistics` | `pqs-GetQueue` |
| POST | `/queues/{queueId}/tickets` | `pqs-CreateTicket` |
| POST | `/queues/{queueId}/call-next` | `pqs-CallNext` |
| GET | `/tickets/{ticketId}` | `pqs-GetTicket` |

Stage `prod` được giới hạn 20 request/giây (burst 10) để không vượt mức 10 Lambda chạy đồng thời của Learner Lab. Request và response của từng route được ghi trong `docs/API_Contract.md`.

**API Gateway WebSocket API** (`pqs-ws-api`, id `08zltz3wki`). Màn hình gọi số mở kết nối `wss://…/prod?queueId=<mã phòng khám>`. Khi gọi số, `pqs-CallNext` tìm các kết nối cùng phòng khám qua GSI `queueId-index` và gửi tin `QUEUE_UPDATE` tới từng kết nối. Kết nối nào đã chết (lỗi 410) thì bị xóa khỏi bảng.

**Amazon SNS.** Topic `pqs-notify` có một email subscription của nhóm. Khi người bệnh tick "nhận email" lúc lấy số và phiếu đó lọt vào 3 lượt kế tiếp, `pqs-CallNext` publish một email "Sắp đến lượt". Email chỉ có số thứ tự và tên phòng khám, không có thông tin cá nhân. Vì cả topic chỉ có một địa chỉ nhận là email thử nghiệm của nhóm, đây mới là bản thử nghiệm, chưa gửi riêng cho từng người bệnh.

**Thời gian chờ ước tính** = số người đang chờ phía trước × `avgServiceMinutes` của phòng khám (Nội tổng quát 10 phút, Nhi 8 phút, Tai Mũi Họng 12 phút, đều là số giả lập). Giao diện luôn ghi đây là ước tính.

### 2.2 Phần giao diện

Bản giao diện đầu tiên (16/12) gồm 5 trang đặt chung một thư mục: `index.html`, `kiosk.html`, `staff.html`, `display.html`, `ticket.html`. Bản này đã được upload lên S3 và dùng khi kiểm thử giao diện (TC01, TC07, TC08, TC08b, TC10); các ca còn lại chạy bằng CLI hoặc Console.

Ngày 18/12 nhóm tách giao diện thành 3 khu vực riêng và bổ sung thêm chức năng. Phần code của đợt này phần lớn do Claude Code viết theo yêu cầu của nhóm (đã khai báo trong Phụ lục B). Backend không thay đổi.

| Khu vực | Trang | Nội dung chính |
|---|---|---|
| Trang chủ | `index.html` | Chỉ có 3 nút dẫn tới 3 khu vực và đồng hồ |
| Người bệnh | `patient/kiosk.html` | Lấy số theo 4 bước: chọn hình thức (đến trực tiếp hoặc có lịch hẹn), chọn chuyên khoa, xác nhận, nhận phiếu điện tử. Thẻ chuyên khoa hiện số người chờ, thời gian chờ dự kiến, phòng nào đang tạm dừng thì bị khóa |
| Người bệnh | `patient/ticket.html` | Tra cứu phiếu bằng mã, tự cập nhật qua WebSocket, báo "Sắp đến lượt" khi còn 3 người trở xuống |
| Nhân viên y tế | `staff/dashboard.html` | Sidebar 4 mục (Tổng quan, Quản lý hàng đợi, Quản lý phòng khám, Thống kê). Có số liệu tổng, bảng phiếu lọc theo trạng thái và tìm theo mã, nút gọi số tiếp theo và bỏ qua lượt |
| Màn hình gọi số | `display/noi-tong-quat.html`, `nhi-khoa.html`, `tai-mui-hong.html` | Số đang gọi chữ rất lớn, 5 số tiếp theo, giờ gọi, âm báo có nút bật/tắt, khung hướng dẫn và thông báo phòng khám |

Một số chức năng nhỏ đã thêm:

- Bấm "Lấy số" hai lần liên tiếp chỉ gửi một request.
- Kiosk có nút chữ lớn và chế độ tương phản cao cho người lớn tuổi.
- Có nút in phiếu hoặc lưu PDF.
- Khi mất mạng hoặc API lỗi, trang báo lỗi rõ ràng và có nút "Thử lại".
- WebSocket bị ngắt thì tự kết nối lại sau vài giây.
- Luồng "Đã có lịch hẹn" dùng file `frontend/data/appointments-demo.json`. File này là dữ liệu thử nghiệm (mã `LH-TEST-01` đến `LH-TEST-03`), giao diện có ghi rõ.

Các nút Gọi lại, Hoàn thành riêng (không gọi số mới), Tạm dừng / mở lại nhận số đã có trên trang nhân viên nhưng bị khóa và ghi "Chưa có API", vì backend chưa có API cho các thao tác này. Nhóm không làm trang đăng nhập giả chỉ để ẩn nút.

### 2.3 Những điểm khác với thiết kế Week 1

| Week 1 | Week 2 | Lý do |
|---|---|---|
| `POST /tickets`, queueId gửi trong body | `POST /queues/{queueId}/tickets` | Đặt mã phòng khám trên đường dẫn cho rõ là lấy số ở phòng nào |
| 3 route REST | 6 route | Kiosk cần danh sách phòng khám; người bệnh cần xem phiếu; nhân viên cần thống kê |
| 4 Lambda `TakeNumber`, `GetQueueStatus`, `CallNext`, `WsConnection` | 6 Lambda (mục 2.1) | Tách `$connect` và `$disconnect` ra 2 function; thêm `GetTicket` |
| Trạng thái `DONE` | `COMPLETED` | Đặt tên rõ nghĩa hơn; `CALLED` đã có nghĩa là đang được gọi/đang khám |
| Bảng `Tickets` có cột `contact` (SĐT/email) | Bỏ, thay bằng cờ `notify` | Không lưu thông tin cá nhân của người bệnh |
| `avgServiceSeconds` tự cập nhật theo thời gian thực | `avgServiceMinutes` cố định | Chưa có dữ liệu thật để tính |
| Cách đưa web lên "quyết định ở Week 2" | Bucket riêng tư, giao diện chạy trên máy | Learner Lab chặn CloudFront OAC/OAI (mục 4) |
| IaC dự kiến làm ở Week 3 | Dùng CloudFormation từ Week 2 | Tránh sót bước khi tạo tay |

Sơ đồ kiến trúc v1 chưa được vẽ lại theo các thay đổi trên. Đây là việc phải làm ở Week 3 (mục 6).

## 3. Kết quả thực hiện

### 3.1 Kiểm thử trên AWS

Các ca kiểm thử TC01–TC10 được chạy trên tài khoản `040942503357`, chủ yếu ngày 16/12/2026; ảnh Lambda và S3 chụp thêm ngày 17–18/12. Phan Minh Nguyệt Anh chạy TC01, TC03–TC06; Nguyễn Bảo Ngân chạy TC02, TC07–TC10. Kết quả chi tiết, kèm giờ chạy, nằm ở `tests/test-results.md` mục 2.

| Ca | Nội dung | Kết quả thực tế | Đánh giá |
|---|---|---|---|
| TC01 | Web trên S3 riêng tư | Thư mục `web/` có đủ file; mở link S3 trực tiếp bị `AccessDenied` | Đạt |
| TC02 | Phiếu lưu trong DynamoDB | 3 bảng Active; `pqs-Tickets` có 37 item với đủ các trạng thái | Đạt |
| TC03 | 20 request lấy số đồng thời | 20/20 trả 201, số 1–20, không trùng số nào | Đạt (lần chạy thứ 3) |
| TC04 | Test Lambda trên Console | `pqs-CreateTicket` trả 201, cấp NTQ-009, chạy 436 ms | Đạt |
| TC04b | Dữ liệu sai | Mã phòng sai 400, phòng không có 404, body hỏng 400 | Đạt |
| TC05, TC05b | Lấy số qua REST, gửi lại cùng `requestId` | 201 NTQ-005; gửi lại cùng `requestId` trả 200 và cùng phiếu, không tạo phiếu mới | Đạt |
| TC06 | Xem hàng đợi, phiếu, thống kê | Các route GET trả 200, số liệu khớp | Đạt |
| TC07, TC08 | WebSocket kết nối và cập nhật | Màn hình hiện "Đã kết nối thời gian thực"; gọi số NTQ-007 thì trang phiếu tự đổi, "gửi tới 2 màn hình" | Đạt |
| TC08b | Chỉ gửi đúng phòng khám | Gọi số Nội tổng quát, màn hình Nhi khoa không đổi | Đạt |
| TC08c | Xóa kết nối khi đóng tab | `pqs-Connections` từ 2 item còn 1 item | Đạt |
| TC09 | Email SNS | Subscription Confirmed; nhận email "Sắp đến lượt: NTQ-005" lúc 14:11 | Đạt |
| TC10 | Thời gian chờ ước tính | 2 người phía trước ra 20 phút, 3 người ra 30 phút (10 phút/lượt) | Đạt |

Ngoài ra nhóm chạy 7 test logic trên máy bằng thư viện moto (giả lập DynamoDB), cả 7 test đều qua. Test trên máy không kiểm tra được tính đồng thời thật, quyền LabRole, WebSocket hay email, nên các phần đó nhóm kiểm tra lại trên AWS như bảng trên.

### 3.2 Kiểm thử giao diện sau khi tách 3 khu vực (18/12)

Phần này do Claude Code chạy bằng công cụ Playwright (trình duyệt tự động) với API thật trên AWS, nhóm theo dõi kết quả. Kết quả nằm ở `tests/test-results.md` mục 4 và 5. Một số kết quả chính:

- Kiosk lấy được số NTQ-011; bấm "Lấy số" hai lần chỉ có 1 request.
- Nhân viên bấm gọi số, màn hình TV và trang tra cứu phiếu cùng cập nhật sau khoảng 3,7 giây.
- Bỏ qua lượt TMH-001 có hộp xác nhận, sau đó TMH-002 được gọi.
- WebSocket bị đóng thì tự kết nối lại sau khoảng 4,5 giây.
- Phòng khám tạm dừng chỉ thử được bằng cách sửa phản hồi ngay trong trình duyệt, vì chưa có API đổi trạng thái `isOpen`.

Sau đó nhóm tự mở các trang mới với API thật và chụp ảnh lúc 03:02–03:04 ngày 18/12 (`evidence/Week2/UI_18-12/`): trang chủ, kiosk lấy số TMH-022, tra cứu phiếu TMH-022, trang quản lý hàng đợi. Chưa có ảnh màn hình gọi số mới [CHƯA CÓ MINH CHỨNG].

### 3.3 Tình trạng từng chức năng

| Chức năng | Tình trạng |
|---|---|
| Lấy số, atomic counter, chống tạo trùng khi gửi lại | Có backend, đã kiểm thử trên AWS |
| Gọi số tiếp theo, bỏ qua lượt | Có backend, đã kiểm thử trên AWS |
| Màn hình gọi số cập nhật qua WebSocket | Có backend, đã kiểm thử trên AWS |
| Email sắp đến lượt (email chung của nhóm) | Có backend, đã kiểm thử trên AWS |
| Thời gian chờ ước tính | Có backend, đã kiểm thử trên AWS |
| Thống kê theo trạng thái | Có backend, đã kiểm thử qua API (TC06) |
| Tra cứu phiếu bằng mã | Có backend, giao diện mới kiểm thử ngày 18/12 |
| Bảng phiếu, lọc, tìm trên trang nhân viên | Chỉ giao diện, đọc từng phiếu qua `GET /tickets/{id}` vì chưa có API danh sách phiếu |
| Luồng "Đã có lịch hẹn" | Chỉ giao diện, dùng dữ liệu thử nghiệm |
| Gọi lại, Hoàn thành riêng, Tạm dừng / mở lại | Có nút trên giao diện nhưng chưa có backend, nút bị khóa |
| Đăng nhập nhân viên | Chưa có giao diện, chưa có backend |
| Email riêng cho từng người bệnh | Chưa làm |
| Cài đặt ca trực | Chưa có giao diện, chưa có backend |
| In phiếu / lưu PDF | Nhóm tự bấm thử trên trình duyệt (Playwright không điều khiển được hộp thoại in) |

## 4. Những vấn đề gặp phải

**Learner Lab chặn CloudFront.** Lần deploy đầu ngày 16/12 bị lỗi ở resource `WebOac` với thông báo `not authorized to perform: cloudfront:CreateOriginAccessControl` (403 AccessDenied). Do lỗi này, các resource khác trong stack bị hủy theo và stack rollback. Nhóm thử tạo OAI là cách cũ hơn thì cũng bị chặn (`cloudfront:CreateCloudFrontOriginAccessIdentity`).

**Script kiểm thử atomic counter chạy sai.** Lần đầu chạy TC03, cả 20 request đều trả 400 "Body phải là JSON hợp lệ". Lỗi nằm ở script test chứ không phải ở Lambda: lệnh `xargs -I{}` thay luôn cặp `{}` trong body JSON bằng số thứ tự, nên Lambda nhận body là một con số và từ chối.

**Sửa file trên CloudShell không ăn.** Nhóm thử sửa script bằng lệnh `sed` dán vào CloudShell nhưng ký tự bị đổi khi dán, lệnh không có tác dụng. Một lệnh dài có `| tee` cũng bị ngắt dòng khi dán nên báo `command not found`.

**Giao diện báo "Failed to fetch".** Mở kiosk trên máy thì không tải được danh sách phòng khám, dù gọi API bằng `curl` vẫn chạy. Nguyên nhân là lỗi CORS: file `api.js` luôn gửi header `Content-Type: application/json`, kể cả với request GET. Có header này, trình duyệt gửi request `OPTIONS` hỏi trước (preflight); các route GET không khai báo `OPTIONS` nên API Gateway trả 403 và trình duyệt chặn luôn request thật. Khi test trên máy với API giả lập thì không gặp, vì trang và API cùng một địa chỉ.

**Trình duyệt vẫn chạy file cũ.** Sau khi sửa `api.js`, trình duyệt Cốc Cốc vẫn báo lỗi. Kiểm tra thì thấy có 2 server cùng chạy ở cổng 8080, và trình duyệt còn giữ file `api.js` cũ trong cache.

**Không thấy Lambda trên Console.** Giao diện Lambda Console của Learner Lab đổi thành mục "Event Functions", nên lúc đầu vào Lambda không thấy function nào để chụp ảnh.

**Ảnh minh chứng WebSocket chưa đủ rõ.** Ảnh màn hình gọi số lần đầu (NTQ-005) có giờ cập nhật 14:54:26, trong khi lúc bấm gọi số là 14:51. Nhìn ảnh không chứng minh được màn hình đổi ngay khi gọi số.

**Bản web trên S3 cũ hơn bản đang chạy.** Bản trong `web/` là bản 16/12, trước khi sửa lỗi CORS và trước khi tách 3 khu vực. Bản này còn có `staff.html`, trong khi API quản lý chưa có xác thực.

**Một số chức năng chưa có API.** Khi làm trang nhân viên, nhóm muốn có nút gọi lại, hoàn thành mà không gọi số mới, tạm dừng nhận số, nhưng backend hiện chỉ có `call-next` với 2 kiểu `complete` và `skip`.

## 5. Cách nhóm xử lý

| Vấn đề | Cách xử lý | Kết quả |
|---|---|---|
| CloudFront bị chặn | Xóa stack lỗi, đổi tham số `ENABLE_CLOUDFRONT=false` rồi deploy lại. Nhóm cân nhắc 3 cách: tạo bucket công khai mới, mở công khai thư mục `web/`, hoặc giữ bucket riêng tư và chạy giao diện trên máy. Nhóm chọn cách thứ ba để không phải thay đổi cấu hình bảo mật của bucket Week 1 | Deploy lần 2 thành công lúc 13:54. Bucket vẫn riêng tư. Đổi lại, nhóm không có link web công khai để demo |
| Script TC03 lỗi | Đổi ký hiệu thay thế của `xargs` từ `{}` thành `@` (`-I@`) | Lần chạy lúc 14:11 đạt 20/20, không trùng số |
| Dán lệnh vào CloudShell bị lỗi | Sửa file trên máy rồi upload lên CloudShell (Actions → Upload file) để chép đè; lệnh dài thì dán trên một dòng. Hộp thoại Download của CloudShell không tự gợi ý đường dẫn bằng Tab nên phải dùng `ls` để xem rồi gõ đủ đường dẫn | Chạy được script đã sửa và tải được file output về máy |
| Lỗi CORS | Sửa `api.js` để chỉ gửi `Content-Type` khi request có body (POST). Request GET thành request đơn giản, trình duyệt không cần preflight | Kiosk tải được 3 phòng khám. Backend không phải sửa |
| Trình duyệt chạy file cũ | Tắt bớt một server ở cổng 8080, thêm `?v=2` vào đường dẫn file JS để trình duyệt tải lại | Trang chạy bản mới |
| Không thấy Lambda | Vào mục Event Functions | Chụp được danh sách 6 function và kết quả Test `pqs-CreateTicket` |
| Ảnh WebSocket chưa rõ | Chạy lại lúc 15:02, đặt trang nhân viên và trang phiếu cạnh nhau trong cùng một ảnh | Ảnh mới thấy trang phiếu tự đổi ngay sau khi bấm gọi số |
| Bản web cũ trên S3 | Sửa `deploy.sh` để không upload thư mục `staff/` và xóa bản `staff` cũ nếu có | **Chưa chạy lại** `deploy.sh`, bản trên S3 vẫn là bản 16/12 |
| Thiếu API | Không sửa backend trong tuần này. Các nút chưa có API bị khóa và ghi "Chưa có API"; đề xuất API cho Week 3 ghi trong `docs/API_Contract.md` mục 7 | Còn tồn tại, chuyển sang Week 3 |

## 6. Những phần chưa hoàn thành

**Chưa có giao diện và chưa có backend:**
- Đăng nhập, phân quyền cho nhân viên. Hiện ai biết URL API cũng gọi số được, nên nhóm chỉ chạy trang nhân viên trên máy, không đưa lên S3.
- Cài đặt ca trực.
- Mã QR trên phiếu.

**Có giao diện nhưng chưa có backend:**
- Gọi lại số đang gọi, hoàn thành lượt khám mà không gọi số mới.
- Tạm dừng / mở lại nhận số. Backend đã từ chối lấy số khi `isOpen = false` nhưng chưa có API để đổi giá trị này.
- Bảng phiếu trên trang nhân viên đang đọc từng phiếu một, vì chưa có API trả danh sách phiếu của một phòng khám.
- Lịch hẹn đang dùng dữ liệu thử nghiệm.

**Đã có backend nhưng chưa kiểm thử đủ:**
- Email SNS chưa được kiểm thử lại sau khi đổi giao diện ngày 18/12.

**Việc khác cần làm ở Week 3:**
- Vẽ sơ đồ kiến trúc v2 cho khớp với hệ thống đã triển khai.
- Chạy lại `deploy.sh` để cập nhật giao diện mới lên S3.
- CloudWatch alarm và dashboard, thu hẹp CORS.
- Mã xác minh khi tra cứu phiếu: mã phiếu hiện đoán được (ví dụ `noi-tong-quat-12`), ai biết mã cũng xem được trạng thái phiếu. Phiếu không chứa thông tin cá nhân nên rủi ro thấp, nhưng vẫn cần xử lý.

## 7. Phân công công việc

Phân công theo thống nhất của nhóm. Số giờ và ngày làm của từng người ghi trong Phụ lục A (`docs/PhuLuc_Worklog_AI_Week2.md`): mỗi người 9,75 giờ.

| Sinh viên | Phụ trách |
|---|---|
| Phan Minh Nguyệt Anh – 24110004 | Giao diện và API: giao diện lấy số, màn hình gọi số; upload giao diện lên S3 và xử lý việc CloudFront bị chặn; REST API; Lambda lấy số và xem hàng đợi; chạy `deploy.sh` trên tài khoản `040942503357`; kiểm thử TC01, TC03–TC06; chụp minh chứng S3, REST API, Lambda |
| Nguyễn Bảo Ngân – 24110034 | Dữ liệu và thông báo: thiết kế bảng DynamoDB, atomic counter; Lambda gọi số và cập nhật trạng thái; WebSocket API và kiểm tra kết nối; SNS topic và thử gửi email; kiểm thử TC02, TC07–TC10; chụp minh chứng DynamoDB, WebSocket, SNS |
| Hai người cùng làm | Cập nhật README, báo cáo Week 2 và worklog |

## 8. Kết luận Week 2

Đến cuối Week 2, các chức năng cốt lõi đã chạy trên AWS và có minh chứng: lấy số không trùng (20 request đồng thời ra 20 số khác nhau), gọi số, màn hình cập nhật qua WebSocket, email sắp đến lượt và thời gian chờ ước tính. Nhóm cũng học được vài điều từ lỗi thực tế: Learner Lab không cho dùng mọi dịch vụ như tài khoản thường; lỗi CORS chỉ lộ ra khi giao diện và API khác địa chỉ; và khi test thất bại thì nên kiểm tra script test trước khi sửa code.

Hệ thống chưa hoàn thiện. Trang nhân viên chưa có xác thực, một số nút chưa có API, chưa có link web công khai, và sơ đồ kiến trúc chưa cập nhật. Week 3 nhóm sẽ tập trung vào bảo mật API nhân viên, CloudWatch, bổ sung các API còn thiếu và cập nhật sơ đồ v2.

## Danh sách minh chứng Week 2

| Hình | Nội dung | File |
|---|---|---|
| 1 | Deploy lần 1 lỗi do Learner Lab chặn tạo OAC | `evidence/Week2/CloudFormation/01b_deploy_error_oac_access_denied.png` |
| 2 | Thử tạo OAI cũng bị chặn | `evidence/Week2/S3/00_cloudfront_oai_access_denied.png` |
| 3 | Deploy lần 2 thành công, in URL REST, WebSocket, SNS | `evidence/Week2/CloudFormation/02_deploy_success_outputs.png` |
| 4 | Thư mục `web/` trong bucket S3 | `evidence/Week2/S3/01_s3_web_objects.png` |
| 5 | Mở trực tiếp link S3 bị `AccessDenied` | `evidence/Week2/S3/03_s3_direct_access_denied.png` |
| 6 | 3 bảng DynamoDB | `evidence/Week2/DynamoDB/01_tables.png` |
| 7 | Các phiếu trong `pqs-Tickets` | `evidence/Week2/DynamoDB/02_ticket_items.png` |
| 8 | Bộ đếm trong `pqs-Queues` | `evidence/Week2/DynamoDB/03_queue_counter.png` |
| 9 | Kết quả 20 request đồng thời | `evidence/Week2/DynamoDB/04_atomic_counter_test.png` |
| 10 | 6 Lambda function | `evidence/Week2/Lambda/01_functions_list.png` |
| 11 | Test `pqs-CreateTicket` trả 201 | `evidence/Week2/Lambda/02_createticket_test.png` |
| 12 | Các route của REST API | `evidence/Week2/API_Gateway_REST/01_resources.png` |
| 13 | Kiểm thử dữ liệu sai và gọi số qua CLI | `evidence/Week2/API_Gateway_REST/03_test_invalid_input_callnext.png` |
| 14 | Màn hình gọi số đã kết nối WebSocket | `evidence/Week2/API_Gateway_WebSocket/02_display_connected_before_call.png` |
| 15 | Trang nhân viên gọi số NTQ-005, gửi tới 1 màn hình | `evidence/Week2/API_Gateway_WebSocket/05_staff_call_sent_1_screen.png` |
| 16 | Màn hình gọi số sau khi gọi NTQ-005 | `evidence/Week2/API_Gateway_WebSocket/06_display_after_call_NTQ-005.png` |
| 17 | Trang nhân viên và trang phiếu cập nhật cùng lúc | `evidence/Week2/API_Gateway_WebSocket/07_staff_call_and_ticket_live_NTQ-007.png` |
| 18 | Màn hình Nhi khoa không đổi khi gọi số Nội tổng quát | `evidence/Week2/API_Gateway_WebSocket/08_queue_isolation_nhi_unchanged.png` |
| 19 | `pqs-Connections` có 2 kết nối | `evidence/Week2/API_Gateway_WebSocket/09_connections_before_close_2_items.png` |
| 20 | Sau khi đóng tab còn 1 kết nối | `evidence/Week2/API_Gateway_WebSocket/10_connections_after_close_1_item.png` |
| 21 | Kiosk hiện số người chờ và thời gian chờ | `evidence/Week2/S3/04_kiosk_wait_estimate.png` |
| 22 | Subscription email đã Confirmed | `evidence/Week2/SNS/02_subscription_confirmed.png` |
| 23 | Email "Sắp đến lượt" nhận được | `evidence/Week2/SNS/03_email_received.png` |
| – | Output CLI deploy và kiểm thử | `evidence/Week2/deploy_output_20261216_0639.txt`, `deploy_output_nocf_20261216_0652.txt`, `test_output_20261216_0711.txt` |
| 24 | Trang chủ giao diện 3 khu vực | `evidence/Week2/UI_18-12/01_home.png` |
| 25 | Kiosk: chọn hình thức khám | `evidence/Week2/UI_18-12/02_kiosk_hinh_thuc_kham.png` |
| 26 | Kiosk: chọn chuyên khoa, số người chờ và thời gian chờ | `evidence/Week2/UI_18-12/03_kiosk_chon_chuyen_khoa.png` |
| 27 | Kiosk: lấy số thành công TMH-022 | `evidence/Week2/UI_18-12/04_kiosk_phieu_TMH-022.png` |
| 28 | Tra cứu phiếu TMH-022 | `evidence/Week2/UI_18-12/05_tra_cuu_phieu_TMH-022.png` |
| 29 | Trang nhân viên: quản lý hàng đợi Tai Mũi Họng | `evidence/Week2/UI_18-12/06_staff_quan_ly_hang_doi.png` |
| – | Màn hình gọi số sau khi tách 3 khu vực | [CHƯA CÓ MINH CHỨNG] |
