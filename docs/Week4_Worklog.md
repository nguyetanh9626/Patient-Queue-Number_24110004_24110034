# Tổng kết & Kế hoạch Worklog Week 4 (26/12 – 28/12/2026)

Repo: https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034

## 1. Công việc đã thực hiện trong tuần và trạng thái thực tế trên AWS

- **Đã triển khai và kiểm chứng trực tiếp trên AWS Learner Lab (`040942503357`, `us-east-1`, ngày 26/12/2026):**
  - **Khắc phục lỗi dùng lại cùng 1 Gmail trên Amazon SNS Filter Policy (`pqs-CreateTicket`):**
    - Trước đó, khi người bệnh lấy phiếu mới bằng một địa chỉ Gmail đã từng đăng ký trên topic `pqs-notify`, `sns.subscribe()` báo lỗi `InvalidParameter: Subscription already exists with different attributes` khiến phiếu hiển thị `SUBSCRIBE_FAILED` (buộc phải dùng alias `+1`, `+2`).
    - Đã bổ sung `_find_email_subscription()` và `_subscribe_email()` trong `backend/lambda/create_ticket.py`: nếu Gmail đã từng xác nhận (`SubscriptionArn` hợp lệ), tự động đọc và gộp thêm `ticketId` mới vào `FilterPolicy` (giữ tối đa 20 mã phiếu gần nhất) qua `sns.set_subscription_attributes()` và trả trạng thái `emailStatus: "CONFIRMED"` mà không cần xác nhận lại.
    - Cập nhật hiển thị trạng thái `CONFIRMED` trên `frontend/assets/patient-kiosk.js`, `frontend/assets/patient-ticket.js` và triển khai lên Lambda `pqs-CreateTicket`.
  - **Bổ sung chức năng Gọi lại phiếu đã bỏ qua (`SKIPPED`) cho bệnh nhân đến trễ ≤ 10 lượt (`pqs-CallNext`, `pqs-GetQueue`, `staff-dashboard.js`):**
    - Mở rộng `POST /queues/{queueId}/call-next` hỗ trợ `{"action": "recall-skipped", "ticketNumber": <số>}` (dùng lại route nhân viên đã có `pqs-StaffAuthorizer`, không phát sinh route mới trên API Gateway).
    - Lưu thêm thuộc tính `maxCalledNumber` trên bảng `pqs-Queues` và trả về trong `queue_summary` (`get_queue.py`) để tính chính xác số lượt trễ (`maxCalledNumber - ticketNumber`), tránh bị sai lệch khi `currentNumber` tạm lùi về số đang gọi lại.
    - Trong 1 DynamoDB transaction: nếu đang có phiếu `CALLED` thì đánh dấu `COMPLETED`, chuyển phiếu `SKIPPED` về `CALLED` (`recalledFromSkipped: true`), cập nhật `currentNumber` và phát WebSocket `QUEUE_UPDATE` tới màn hình TV. Nếu trễ > 10 lượt thì từ chối `409` và hướng dẫn người bệnh lấy số mới. Lần bấm **Gọi số tiếp theo** kế tiếp vẫn nhảy đúng sang phiếu `WAITING` tiếp theo.
    - Giao diện nhân viên (`frontend/assets/staff-dashboard.js`): thêm nút **“Gọi lại”** ngay trên từng dòng phiếu `SKIPPED` (khi trễ ≤ 10 lượt) và nhãn **“Quá 10 lượt”** (khi trễ > 10 lượt); tăng `TICKET_WINDOW` từ `50` lên `200` để hiển thị đầy đủ danh sách phiếu (bao gồm các phiếu đầu đã bỏ qua/đang gọi) và tính chính xác vị trí cho toàn bộ phiếu đang chờ; tăng version cache-busting (`?v=11`, `?v=7`) trong `dashboard.html`, `kiosk.html`, `ticket.html`.
    - Đã triển khai `call_next.py`, `get_queue.py` lên Lambda `pqs-CallNext` và `pqs-GetQueue`.
  - **Kiểm thử tự động cục bộ (`tests/test_lambda_local.py`):**
    - Bổ sung test case dùng lại Gmail đã confirm (tự gộp `FilterPolicy`, trả `CONFIRMED`) và `test_w3_recall_skipped_within_10_turns` (trễ 10 lượt → `200`, trễ 11 lượt → `409`, gọi tiếp đúng số `WAITING`, kiểm tra đầu vào sai `400`/`404`/`409`). Kết quả: **PASS 17/17 unit tests**.
- **Vấn đề gặp phải & cách xử lý:**
  - **Trùng SNS Subscription khi dùng lại 1 Gmail:** Đã kiểm chứng trước bằng alias `+1` (nhận email thật `NTQ-046`), sau đó xử lý triệt để trong `create_ticket.py` bằng `list_subscriptions_by_topic` + `set_subscription_attributes`.
  - **Trình duyệt giữ cache file JS cũ (`staff-dashboard.js?v=9`):** Khi mở trang quản lý hàng đợi không thấy nút **Gọi lại** dù đã sửa file → tăng tham số `?v=10` (và `?v=7` cho trang người bệnh) để trình duyệt tải bản mới ngay khi nhấn `F5`.

## 2. Phân chia công việc Week 4 trong 3 ngày (26/12 – 28/12/2026)

### Phan Minh Nguyệt Anh – 24110004

| Ngày | Công việc phụ trách | Trạng thái | Số giờ thực tế | Đường dẫn commit |
|---|---|---|---|---|
| **26/12** | Rà soát `README.md`, `API_Contract.md`, `aws/resource_inventory.md`, kiểm tra cấu hình S3/CloudFront OAC và tạo sơ đồ kiến trúc AWS v2 (`PatientQueue_Architecture_v2.png` / `.drawio`) | Đã push (26/12) | 3,0 | https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034/commit/e3a2411 |
| **27/12** | Đồng bộ stack `pqs-week2` + `s3://.../web/` bằng `deploy.sh` trên CloudShell, sửa lỗi so sánh UTF-8 trong `staff_auth.py`; kiểm thử `W4-TC01` (`NTQ-078` tái dùng email gốc `CONFIRMED` + nhận Gmail thật), `W4-TC07` (`NTQ-078` tự chuyển `Đang được gọi`), kiểm tra chi phí thực tế Learner Lab (`Used $0.5 of $50`) và lưu 5 ảnh minh chứng vào `evidence/Week4/` | Đã push (27/12) | 3,0 | https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034/commit/403fb24 |
| **28/12** | Chụp AWS Billing (\$0,61) & Cost Explorer theo Service, chuẩn bị kịch bản, diễn tập & quay Video Demo (≤ 10 phút, phần 1–5); hoàn thiện Final Report Word (`P887_Final_Report_24110004_24110034.docx`) lưu Google Drive kèm link trong `Week4_Report.md` (không push file Word/Video lên Git) | Hoàn thành (28/12) | 3,0 | https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034/commit/85abb14 |

### Nguyễn Bảo Ngân – 24110034

| Ngày | Công việc phụ trách | Trạng thái | Số giờ thực tế | Đường dẫn commit |
|---|---|---|---|---|
| **26/12** | Kiểm thử gửi email SNS thực tế (`NTQ-046`), sửa lỗi dùng lại cùng 1 Gmail trên `pqs-notify` (`create_ticket.py`, `patient-kiosk.js`, `patient-ticket.js`, `kiosk.html`, `ticket.html`) và deploy lên Lambda `pqs-CreateTicket` | Đã push (26/12) | 1,5 | https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034/commit/3bbfddf |
| **26/12** | Bổ sung gọi lại phiếu `SKIPPED` ≤ 10 lượt (`call_next.py`, `get_queue.py`, `staff-dashboard.js`, `dashboard.html`), tăng danh sách phiếu lên `200`, xóa `TOPIC_ARN` lặp trong `template.yaml`, chạy 17/17 unit test PASS và deploy `pqs-CallNext` & `pqs-GetQueue` lên AWS | Đã push (26/12) | 2,0 | https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034/commit/f616dcd |
| **27/12** | Bổ sung unit test số 18 (`test_w4_ticket_lifecycle_soon_email_and_called` – 18/18 PASS); kiểm thử trực tiếp trên AWS & trình duyệt cho `W4-TC02` (gọi lại `TMH-009` trễ 4 lượt thành công), `W4-TC04` (bảng đủ `84/84` phiếu), `W4-TC06` (CloudWatch `pqs-dashboard` đủ 7 Lambda + 4 Alarms `OK`) và lưu 5 ảnh minh chứng vào `evidence/Week4/` | Đã push (27/12) | 2,5 | https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034/commit/e927d98 |
| **28/12** | Diễn tập & quay Video Demo (≤ 10 phút, phần 6–9: WebSocket 2 TV + Trang tra cứu tự đổi trạng thái, Gmail SNS, AWS Console & Tổng kết); dọn dẹp sạch tài nguyên AWS (xóa stack `pqs-week2` & bucket S3), rà soát Test Report, Worklog, AI Declaration và chốt repo (Word/Video nộp qua Google Drive) | Hoàn thành (28/12) | 3,0 | https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034/commit/8520ead và https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034/commit/aee875c |

## 3. Số giờ làm việc của từng thành viên (Week 4 & tổng 4 tuần)

| Sinh viên | Số dòng việc Week 4 | Giờ Week 4 | Yêu cầu ≥ 8 giờ/tuần | Tổng 4 tuần (W1+W2+W3+W4) |
|---|---|---|---|---|
| Phan Minh Nguyệt Anh – 24110004 | 3 | **9,0** | **Đạt** | **36,75** *(8,5 + 9,75 + 9,5 + 9,0)* |
| Nguyễn Bảo Ngân – 24110034 | 4 | **9,0** | **Đạt** | **36,75** *(8,5 + 9,75 + 9,5 + 9,0)* |
| **Tổng nhóm** | **7** | **18,0** | **Đạt** | **73,50** |

## 4. Tổng kết trạng thái hoàn thành Week 4 (28/12/2026)

| Việc | Trạng thái |
|---|---|
| Sơ đồ kiến trúc v2 (`PatientQueue_Architecture_v2.png` & `.drawio`), đồng bộ `README.md`, `API_Contract.md`, `resource_inventory.md` | **Đã hoàn thành & push (26/12)** |
| Đồng bộ `deploy.sh`, fix UTF-8 `staff_auth.py`, 18/18 unit test PASS, chụp đủ 10 ảnh minh chứng thật vào `evidence/Week4/` (gồm chi phí `$0.50 / $50.00`) | **Đã hoàn thành & push (27/12)** |
| Quay Video Demo (`P887_Demo_Video_24110004_24110034.mp4`), hoàn thiện Final Report Word (`P887_Final_Report_24110004_24110034.docx`) đủ 9 mục chuẩn Rubric và đóng gói thư mục `P887_24110004_24110034` nộp qua Google Drive (chỉ gắn link trong `Week4_Report.md`, không push file Word/Video lên Git) | **Đã hoàn thành (28/12)** |
